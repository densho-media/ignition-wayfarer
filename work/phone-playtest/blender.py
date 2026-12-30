"""Blender's command line on the bpy module (PyPI, same version as CI): --version, --python FILE, --python-expr, one .blend, -- args."""
import runpy, sys, traceback
import bpy
argv = sys.argv[1:]
if '--version' in argv:
    print('Blender', bpy.app.version_string); sys.exit(0)
own = argv[:argv.index('--')] if '--' in argv else argv
sys.argv = ['blender', *argv]
code, i, factory = 1, 0, '--factory-startup' in own
if factory:
    bpy.ops.wm.read_factory_settings(use_empty=False)
while i < len(own):
    a = own[i]
    if a in ('--background', '-b', '--factory-startup'): i += 1; continue
    if a == '--python-exit-code': code = int(own[i + 1]); i += 2; continue
    if a in ('--addons', '--log-level'): i += 2; continue
    try:
        if a in ('--python', '-P'):
            import os
            sys.path.insert(0, os.path.dirname(os.path.abspath(own[i + 1])))
            runpy.run_path(own[i + 1], run_name='__main__'); i += 2; continue
        if a == '--python-expr': exec(own[i + 1], {'__name__': '__main__'}); i += 2; continue
        if a.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=a); i += 1; continue
    except SystemExit as e:
        if e.code not in (None, 0):
            print('exit', e.code); sys.exit(e.code if isinstance(e.code, int) else 1)
        i += 2; continue
    except BaseException:
        traceback.print_exc(); sys.exit(code)
    print('unknown argument', a); i += 1
