"""Batched replacements for the archive's per-element loops (fe.Model.assemble, element_forces). Same matrices, checked in outer_frame.py `selfcheck`."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import fe

ORIGINAL = dict(assemble=fe.Model.assemble, element_forces=fe.Model.element_forces, solve_static=fe.Model.solve_static)


def _geometry(m):
    key = (len(m.el), len(m.X))
    if getattr(m, '_geo_key', None) != key:
        beams = [i for i, e in enumerate(m.el) if e['kind'] != 'spring']
        frames = [m.frame(m.el[i]) for i in beams]
        m._geo = dict(beams=np.array(beams), L=np.array([f[0] for f in frames]), T=np.array([f[2] for f in frames]),
                      dofs=np.array([m._dofs(m.el[i]) for i in beams]), truss=np.array([m.el[i]['kind'] == 'truss' for i in beams]))
        m._geo_key = key
    return m._geo


def _sections(m, g):
    rows = [(e['mat']['E'], e['mat']['G'], e['mat']['rho'], s['A'], s['Iy'], s['Iz'], s['J'], e['on'])
            for e, s in ((m.el[i], m.el[i]['sec']) for i in g['beams'])]
    return np.array(rows, float).T


def _bending(k, diag, cross, v, th, sign):
    a12, a6, a4, a2 = diag
    for i, j, val in ((v, v, a12), (v+6, v+6, a12), (v, v+6, cross), (v, th, sign*a6[0]), (v, th+6, sign*a6[1]), (v+6, th, sign*a6[2]),
                      (v+6, th+6, sign*a6[3]), (th, th, a4), (th+6, th+6, a4), (th, th+6, a2)):
        k[:, i, j] += val
        if i != j:
            k[:, j, i] += val


def _local(m, which, N=None):
    g = _geometry(m); E, G, rho, A, Iy, Iz, J, on = _sections(m, g); L = g['L']; k = np.zeros((len(L), 12, 12)); flex = ~g['truss']
    if which == 'K':
        ea = E*A/L; gj = G*J/L*flex
        k[:, 0, 0] = k[:, 6, 6] = ea; k[:, 0, 6] = k[:, 6, 0] = -ea; k[:, 3, 3] = k[:, 9, 9] = gj; k[:, 3, 9] = k[:, 9, 3] = -gj
        for v, th, I, sign in ((1, 5, Iz*flex, 1.0), (2, 4, Iy*flex, -1.0)):
            q = 6*E*I/L**2; _bending(k, (12*E*I/L**3, (q, q, -q, -q), 4*E*I/L, 2*E*I/L), -12*E*I/L**3, v, th, sign)
    elif which == 'M':
        w = rho*A*L; Jp = (Iy+Iz)/np.maximum(A, 1e-12); c = w/420
        k[:, 0, 0] = k[:, 6, 6] = w/3; k[:, 0, 6] = k[:, 6, 0] = w/6
        k[:, 3, 3] = k[:, 9, 9] = w*Jp/3; k[:, 3, 9] = k[:, 9, 3] = w*Jp/6
        for v, th, sign in ((1, 5, 1.0), (2, 4, -1.0)):
            _bending(k, (156*c, (22*L*c, -13*L*c, 13*L*c, -22*L*c), 4*L*L*c, -3*L*L*c), 54*c, v, th, sign)
    elif which == 'G' and N is not None:
        n = np.array([N[i] for i in g['beams']], float); c = n/(30*L)
        for v, th, sign in ((1, 5, 1.0), (2, 4, -1.0)):
            q = 3*L*c; _bending(k, (36*c, (q, q, -q, -q), 4*L*L*c, -L*L*c), -36*c, v, th, sign)
    return g, k*on[:, None, None]


def assemble(m, which='K', N=None):
    g, k = _local(m, which, N); T = g['T']; kg = np.einsum('eji,ejk,ekl->eil', T, k, T, optimize=True); d = g['dofs']
    r = np.repeat(d, 12, axis=1).ravel(); c = np.tile(d, (1, 12)).ravel(); v = kg.ravel(); n = m.ndof
    if which == 'K':
        R, C, V = [r], [c], [v]
        for e in m.el:
            if e['kind'] == 'spring' and e['on']:
                q = m._dofs(e); s = np.array(e['k6'])
                R.append(np.r_[q, q]); C.append(np.r_[q, q[6:], q[:6]]); V.append(np.r_[s, s, -s, -s])
        r, c, v = map(np.concatenate, (R, C, V))
    M = sp.coo_matrix((v, (r, c)), shape=(n, n)).tocsr(); diag = M.diagonal()
    if which == 'K':
        z = np.where(np.abs(diag) < 1e-12)[0]
        if len(z):
            M = M+sp.coo_matrix((np.full(len(z), 1e-3*max(1.0, np.abs(diag).max()*1e-12)), (z, z)), shape=(n, n)).tocsr()
    if which == 'M':
        z = np.where(np.abs(diag) < 1e-15)[0]
        if len(z):
            M = M+sp.coo_matrix((np.full(len(z), 1e-6), (z, z)), shape=(n, n)).tocsr()
        lumped = np.zeros(n)
        for nd, w in m.pm.items():
            lumped[6*nd:6*nd+3] += w
        M = M+sp.diags(lumped)
        if m.pi:
            rot = [(6*nd+3+a, 6*nd+3+b, J[a][b]) for nd, J in m.pi.items() for a in range(3) for b in range(3) if J[a][b]]
            R, C, V = zip(*rot); M = M+sp.coo_matrix((V, (R, C)), shape=(n, n)).tocsr()
    return M.tocsr()


def element_forces(m, u):
    g, k = _local(m, 'K'); ul = np.einsum('eij,ej->ei', g['T'], u[g['dofs']]); f = np.einsum('eij,ej->ei', k, ul); out = [None]*len(m.el)
    My = np.maximum(np.abs(f[:, 4]), np.abs(f[:, 10])); Mz = np.maximum(np.abs(f[:, 5]), np.abs(f[:, 11]))
    for i, j in enumerate(g['beams']):
        if m.el[j]['on']:
            out[j] = dict(L=g['L'][i], N=f[i, 6], Vy=f[i, 7], Vz=f[i, 8], T=f[i, 9], My=My[i], Mz=Mz[i])
    return out


def install():
    fe.Model.assemble, fe.Model.element_forces, fe.Model.solve_static = assemble, element_forces, solve_static


def selfcheck(b, u):
    N = [f['N'] if f else 0.0 for f in element_forces(b.m, u)]
    worst = {w: float(abs(assemble(b.m, w, N)-ORIGINAL['assemble'](b.m, w, N)).max()/abs(ORIGINAL['assemble'](b.m, w, N)).max()) for w in 'KMG'}
    a, c = element_forces(b.m, u), ORIGINAL['element_forces'](b.m, u)
    worst['forces'] = max(abs(p['N']-q['N']) for p, q in zip(a, c) if p)/max(abs(q['N']) for q in c if q)
    b.apply_thrust(b.cfg['thrust']); p, q = (f(b.m, inertia_relief=True)['u'] for f in (solve_static, ORIGINAL['solve_static']))
    worst['solve'] = float(np.abs(p-q).max()/np.abs(q).max())
    return worst


SHIFT = 1e-3


def solve_static(m, F=None, inertia_relief=False, thermal=False, K=None, M=None, cache=None):
    """Inertia relief through one sparse factor of K + SHIFT M and three corrections; the archive's bordered system gives the same field."""
    if thermal or not inertia_relief or m.fixed:
        return ORIGINAL['solve_static'](m, F, inertia_relief, thermal, K, M, cache)
    cache = {} if cache is None else cache
    K = m.assemble('K') if K is None else K; M = m.assemble('M') if M is None else M; Fv = m.load_vector() if F is None else F.copy()
    if 'lu' not in cache:
        cache['Phi'] = m.rigid_modes(M); cache['lu'] = spla.splu((K+SHIFT*M).tocsc(), permc_spec='MMD_AT_PLUS_A', options=dict(SymmetricMode=True, DiagPivotThresh=0.01))
    Phi, c = cache['Phi']; MPhi = M @ Phi; Mr = Phi.T @ MPhi; q = np.linalg.solve(Mr, Phi.T @ Fv); Fv = Fv-MPhi @ q; u = np.zeros_like(Fv)
    for _ in range(4):
        u = cache['lu'].solve(Fv+SHIFT*(M @ u)); u -= Phi @ np.linalg.solve(Mr, MPhi.T @ u)
    residual = float(np.abs(K @ u-Fv).max())
    return dict(u=u, reactions={}, accel=dict(lin=q[:3], ang=q[3:], cm=c, multiplier_residual=residual), F=Fv, residual_free=residual)
