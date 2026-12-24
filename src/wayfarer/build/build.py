"""Build small component libraries, subsystem libraries, and the one vehicle assembly."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import shutil
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src/wayfarer'),str(ROOT/'src/wayfarer/build'),str(ROOT/'src/wayfarer/components')]
import reuse
SOURCES=reuse.Sources(ROOT)     # hashed before the imports below read the code
from spec import load, buildable_configurations
from common import begin, empty, save, link_instance, group, move
from recipes import build_component, build_subsystem, entry_guides, human_reference, hero_cameras
from rig import rig
import sim_rig
import vertex_cluster
import flight_timeline
import modules
import detail

ENTRY=str(Path(__file__).resolve().relative_to(ROOT))
RIG_ENTRY=str(Path(sim_rig.__file__).resolve().relative_to(ROOT))
COMPONENTS=['VERTEX_ENGINE','FIJI_ENGINE','VERTEX_RESEARCH','NOZZLE','RADIATOR','RING_SECTOR','INTERIOR_HABITATION','INTERIOR_WORK','INTERIOR_GARDEN']
SUBSYSTEMS=['STRUCTURE','HABITAT_A','HABITAT_B','HABITAT','STORAGE','SHIELDING','SERVICE','POWER_STORAGE','ROTOR_INTERFACE','CREW_TRANSFER','EYE','FORWARD_SHIELD','DEBUG_MAGNETICS','DEBUG_SEPARATRICES','DEBUG_OPTICS','PROPULSION','PROPULSION_CLUSTER','THERMAL','HULL','DRONES']
HULL_FAMILY={'HULL'}
# The two propulsion representations ([propulsion_representation]): the vehicle links only the active one.
PROPULSION_FAMILY={'PROPULSION','PROPULSION_CLUSTER'}
# P1F engineering overlays: built before PROPULSION, which links them as DRIVE_DEBUG_* instances whose hide flags follow
# the drive control's toggles (saved off). Vehicles never link them directly.
DEBUG_FAMILY=['DEBUG_MAGNETICS','DEBUG_SEPARATRICES','DEBUG_OPTICS']
# One engineering asset per ring (docs/MODULES.md, WF-RING-A / WF-RING-B): built before HABITAT, the habitat assembly that links both
# (and holds the whole-habitat rotor actions). A ring target rewrites only its own ring and the detail on it (not the vehicle, which sees
# the ring through the assembly's link); HABITAT rebuilds all three and the vehicle.
RING_FAMILY=['HABITAT_A','HABITAT_B']
# The vehicle file's outliner (AGENTS.md "Where things go"): each linked assembly in its system group under 10_SHIP; the scale
# figures (one group each), the review cameras and the simulation rig in their own groups. Grouping only: no object, transform or
# link changes, so the geometry fingerprint is unaffected.
SYSTEM_GROUPS={'STRUCTURE':['STRUCTURE','HULL'],'DRIVE':['PROPULSION','PROPULSION_CLUSTER','SHIELDING','POWER_STORAGE','STORAGE'],'THERMAL':['THERMAL'],
               'HABITAT':['HABITAT','ROTOR_INTERFACE','CREW_TRANSFER'],'FORWARD':['FORWARD_SHIELD','EYE'],'SERVICE':['SERVICE','DRONES']}
# Outliner colour per system (Blender COLOR_01..08: red, orange, yellow, green, blue, violet, pink, brown); helpers stay uncoloured.
SYSTEM_COLORS={'STRUCTURE':'COLOR_08','DRIVE':'COLOR_01','THERMAL':'COLOR_02','HABITAT':'COLOR_04','FORWARD':'COLOR_05','SERVICE':'COLOR_03'}
LIMBS=('Arm','Leg','Head','Torso','Arrester','Hand','Foot','Pelvis','Neck','Body','Spine','Thigh','Shin')


def figure(name):
    """The scale figure a Human_* part belongs to: the name up to its first limb word ('Human_Entry_Leg_1' -> 'Entry')."""
    words=name.split('_')[1:]
    i=next((k for k,w in enumerate(words) if w in LIMBS),len(words))
    return '_'.join(words[:i]) or 'Standing'


def organize(c):
    system={a:g for g,members in SYSTEM_GROUPS.items() for a in members}
    ship=group(c,'10_SHIP');groups={}
    present={system.get(o.name[len('Assembly_'):],'OTHER') for o in c.objects if o.get('kind')=='instance' and o.name.startswith('Assembly_')}
    for g in [g for g in SYSTEM_GROUPS if g in present]+(['OTHER'] if 'OTHER' in present else []):   # outliner order 11..16
        groups[g]=group(ship,f'{11+list(SYSTEM_GROUPS).index(g) if g in SYSTEM_GROUPS else 19}_{g}',SYSTEM_COLORS.get(g,'NONE'))
    for obj in list(c.objects):
        kind=obj.get('kind','')
        if kind=='instance' and obj.name.startswith('Assembly_'):
            g=system.get(obj.name[len('Assembly_'):],'OTHER')
            target=groups[g]
        elif kind=='asset_root':
            target=ship
        elif kind=='scale_reference':
            target=group(group(c,'20_HUMAN_SCALE'),f'HUMAN_{figure(obj.name)}')
        elif obj.type=='CAMERA':
            target=group(c,'30_CAMERAS')
        elif kind.startswith('sim_'):
            target=group(c,'40_SIM_RIG')
        else:
            continue
        move(obj,target)
# Production files that no longer exist (path under assets/wayfarer -> why). A full build moves each one that is still on disk
# into its own milestones/ folder as <stem>_RETIRED_<UTC>.blend, after checking that nothing hand-made would be lost. Never deleted.
RETIRED={'WF_WAYFARER_001_BURN.blend':'FGR-002 single vehicle; HIGH_POWER is a preset',
         'subsystems/WF_HABITAT_BURN.blend':'FGR-002 no habitat retraction (H3, MEC-011)',
         'subsystems/WF_ROTOR_BAY_DOORS.blend':'FGR-002 no rotor-bay doors (14!A5, H3)',
         'components/WF_HABITAT_POD.blend':'FGR-003 rigid rings: pods replaced by ring sectors (08!A4, H3)'}


def retirement_blockers(path):
    """Open one retired file and list content a retirement would lose; empty when it is a clean generated asset."""
    import bpy
    from common import OWNER
    stem=path.stem
    bpy.ops.wm.open_mainfile(filepath=str(path))
    blockers=[]
    if bpy.context.scene.get('wf_asset')!=stem:blockers.append(f'scene wf_asset is {bpy.context.scene.get("wf_asset")!r}, not {stem!r}')
    art=bpy.data.collections.get(f'ART_{stem}')
    if art is not None and (art.objects or art.children):blockers.append(f'ART_{stem} holds {[o.name for o in art.all_objects]+[c.name for c in art.children]}')
    foreign=[o.name for o in bpy.data.objects if o.library is None and o.get('wf_owner')!=OWNER]
    if foreign:blockers.append(f'objects not owned by {OWNER}: {foreign[:12]}')
    allowed={stem,f'GEN_{stem}',f'ART_{stem}'}
    extra=[c.name for c in bpy.data.collections if c.library is None and c.name not in allowed]
    if extra:blockers.append(f'collections other than {sorted(allowed)}: {extra[:12]}')
    owned={o.name for o in bpy.data.objects if o.library is None and o.get('wf_owner')==OWNER}
    for action in bpy.data.actions:
        if action.library is not None or action.get('wf_owner')==OWNER:continue
        # A local action must be generator-owned, or be used only by generator-owned objects.
        users=[o.name for o in bpy.data.objects if o.library is None and o.animation_data and o.animation_data.action==action and o.name not in owned]
        if users:blockers.append(f'action {action.name!r} is not generated and drives {users[:6]}')
    return blockers


def retire(assets):
    """Move every RETIRED file still present to its milestones/ folder. Aborts (nonzero) listing the content when a file holds anything
    that is not generator-owned; nothing is moved in that case."""
    import bpy
    present=[(rel,assets/rel) for rel in RETIRED if (assets/rel).is_file()]
    problems={rel:retirement_blockers(path) for rel,path in present}
    problems={rel:b for rel,b in problems.items() if b}
    if problems:
        raise SystemExit('WF_RETIRE_BLOCKED '+'; '.join(f'{rel}: {" | ".join(b)}' for rel,b in problems.items()))
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    for rel,path in present:
        # Release the open file before moving it.
        bpy.ops.wm.read_factory_settings(use_empty=True)
        directory=path.parent/'milestones';directory.mkdir(exist_ok=True)
        moved=[]
        for source,suffix in [(path,'.blend'),(path.with_name(path.name+'1'),'.blend1')]:
            if source.is_file():
                destination=directory/f'{path.stem}_RETIRED_{stamp}{suffix}'
                shutil.move(str(source),str(destination));moved.append(destination)
        print(f'WF_RETIRED {rel} -> {moved[0].relative_to(assets)}',flush=True)


def load_generators():
    """Import every generator module and detail pack up front, so what runs at import is the same for every asset."""
    import importlib
    import production_detail
    for rel in sorted(SOURCES.level):
        if not reuse.is_pack(rel):importlib.import_module(Path(rel).stem)
    production_detail.load_packs()


def build_characters(root,s,spec_text,source_text):
    """IND-001: the induction figures and their cameras in their own asset (assets/characters/), never linked into the vehicle."""
    from figures import characters
    name=s['characters']['asset'];path=root/'assets/characters'/f'{name}.blend'
    coll,c=begin(path,name);characters(c,s);save(path,coll,spec_text,source_text)


def build_station(root,s,spec_text,source_text):
    """STN-002: the development station's docking context in its own asset (assets/station/), never linked into the vehicle."""
    from dock_station import build as station_build
    name=s['station']['context']['asset'];path=root/'assets/station'/f'{name}.blend';path.parent.mkdir(parents=True,exist_ok=True)
    coll,c=begin(path,name);station_build(c,s);save(path,coll,spec_text,source_text)


def detail_targets(s):
    """{DETAIL_<assembly> target: assembly} of every registered detail pack assembly (docs/MODULES.md)."""
    return {modules.target(a):a for a in modules.assemblies(s['detail_packs'])}


def build_detail(root,assets,s,assembly,spec_text,source_text,rebind=False):
    """One detail asset, assets/wayfarer/detail/WF_DETAIL_<assembly>.blend: the assembly in its anchor frame plus its contract stamps; hand-authored
    meshes in its ART_ collection are kept and adopted (detail.adopt)."""
    name=modules.asset_name(assembly);path=assets/modules.ASSET_DIR/f'{name}.blend'
    coll,c=begin(path,name);detail.build(c,s,assembly);imported=detail.import_authored(c,s,root,assembly);detail.stamp(coll,s,root,assembly)
    authored=detail.adopt(name,s,root,assembly,rebind)
    save(path,coll,spec_text,source_text)
    print('WF_DETAIL',name,len(c.objects)-len(imported),'generated',len(imported),'imported',len(authored),'adopted',flush=True)


def build_one_component(assets,name,s,spec_text,source_text,root):
    path=assets/f'components/WF_{name}.blend'
    coll,c=begin(path,f'WF_{name}')
    build_component(name,c,s)
    detail.attach(c,s,assets,name,root)
    save(path,coll,spec_text,source_text)


def build_one_subsystem(assets,name,s,spec_text,source_text,root):
    path=assets/f'subsystems/WF_{name}.blend'
    coll,c=begin(path,f'WF_{name}')
    build_subsystem(name,c,s,assets)
    detail.attach(c,s,assets,name,root)
    save(path,coll,spec_text,source_text)


def build(root=ROOT, target='all', rebind=False, reuse_current=False):
    """Build `target`. With reuse_current an asset whose recorded inputs are unchanged is kept (reuse.py); --rebind always builds."""
    import bpy
    SOURCES.read_data(root,f'{bpy.app.version_string} {bpy.app.build_hash.decode()} python {sys.version}')
    records=reuse.Build(root,SOURCES,reuse=reuse_current and not rebind)
    with records.tracing(load_generators):
        build_target(records,root,target,rebind)
    print(f'WF_BUILT {len(records.built)} built, {len(records.reused)} reused',flush=True)


def build_target(records,root,target,rebind):
    s,_,spec_text,source_text=load(root)
    assets=root/'assets/wayfarer'
    details=detail_targets(s)
    valid=['all','vehicle',*COMPONENTS,*SUBSYSTEMS,'CHARACTERS','STATION',*details]
    # Several detail targets, or several component/subsystem targets, may be joined with '+' (a pack with several assemblies, or a new
    # pack on two hosts): one build of exactly those files instead of a full one.
    names=target.split('+')
    if any(n not in valid for n in names) or (len(names)>1 and not (set(names)<=set(details) or set(names)<=set(COMPONENTS)|set(SUBSYSTEMS))):
        raise ValueError(f'target must be one of {valid}, or several DETAIL_* or several component/subsystem targets joined with +')
    def characters():records.output(root/'assets/characters'/f"{s['characters']['asset']}.blend",lambda:build_characters(root,s,spec_text,source_text))
    def station():records.output(root/'assets/station'/f"{s['station']['context']['asset']}.blend",lambda:build_station(root,s,spec_text,source_text))
    def detail_asset(a):records.output(assets/modules.ASSET_DIR/f'{modules.asset_name(a)}.blend',lambda:build_detail(root,assets,s,a,spec_text,source_text,rebind))
    def subsystem(name):records.output(assets/f'subsystems/WF_{name}.blend',lambda:build_one_subsystem(assets,name,s,spec_text,source_text,root))
    if target=='CHARACTERS':
        characters();return
    if target=='STATION':
        station();return
    if set(names)<=set(details):
        # A detail-only change rewrites its own files: the host links them, and the vehicle sees them through that nested link.
        for n in names:detail_asset(details[n])
        modules.write(s,root);return
    if set(names)<=set(RING_FAMILY):
        # A ring target likewise rewrites its own ring asset and the detail on it: the habitat assembly links the ring, and the vehicle
        # sees it through that nested link, so neither the other ring, the assembly nor the vehicle is rewritten.
        rings=[x for x in RING_FAMILY if x in names]
        for a in details.values():
            if modules.anchor_host(modules.assemblies(s['detail_packs'])[a]['anchor']) in rings:
                detail_asset(a)
        for name in rings:subsystem(name)
        modules.write(s,root);return
    if set(s['interior']['components'].values())!={c for c in COMPONENTS if c.startswith('INTERIOR_')}:raise ValueError('interior.components must match the INTERIOR_ components')
    dependencies={'NOZZLE':['PROPULSION'],'VERTEX_ENGINE':['PROPULSION_CLUSTER'],'FIJI_ENGINE':['PROPULSION_CLUSTER'],'VERTEX_RESEARCH':[],'RADIATOR':['THERMAL'],'RING_SECTOR':RING_FAMILY}
    dependencies|={c:RING_FAMILY for c in COMPONENTS if c.startswith('INTERIOR_')}
    parts,systems=[],[]
    for n in names:
        if n in COMPONENTS:p,q=[n],dependencies[n]
        elif n=='all':p,q=COMPONENTS,SUBSYSTEMS
        elif n=='PROPULSION':p,q=[],[*DEBUG_FAMILY,'PROPULSION']
        elif n in DEBUG_FAMILY:p,q=[],[n,'PROPULSION']
        elif n=='HABITAT':p,q=[],[*RING_FAMILY,'HABITAT']
        elif n in SUBSYSTEMS:p,q=[],[n]
        else:p,q=[],[]
        parts+=[x for x in p if x not in parts];systems+=[x for x in q if x not in systems]
    parts=[x for x in COMPONENTS if x in parts];systems=[x for x in SUBSYSTEMS if x in systems]     # build order
    # Detail assets first: their hosts link them. A host rebuild also rebuilds its own details (they read the host's pure geometry).
    hosts=set(parts)|set(systems)
    for a in details.values():
        if modules.anchor_host(modules.assemblies(s['detail_packs'])[a]['anchor']) in hosts:
            detail_asset(a)
    for name in parts:records.output(assets/f'components/WF_{name}.blend',lambda:build_one_component(assets,name,s,spec_text,source_text,root))
    for name in systems:subsystem(name)
    records.output(assets/f"{s['vehicle']['asset']}.blend",lambda:build_vehicle(assets,s,spec_text,source_text),entries=[ENTRY])
    if names==['all']:retire(assets)
    # The greeting staging follows the entry stations (SERVICE).
    if 'all' in names or 'SERVICE' in names:characters()
    # The station's docking context follows Dock_Primary and the corridor (SERVICE, HULL, FORWARD_SHIELD, HABITAT).
    if 'all' in names or set(names)&{'SERVICE','HULL','FORWARD_SHIELD','HABITAT'}:station()
    # The rig contract travels with the vehicle so fixtures stay self-consistent.
    records.computed(root/sim_rig.OUTPUT,RIG_ENTRY,lambda:print('WF_SIM_RIG',sim_rig.write(root),flush=True))
    print('WF_MODULE_CONTRACTS',modules.write(s,root),flush=True)
    print('WF_FLIGHT_TIMELINE',flight_timeline.write(root),flush=True)


def build_vehicle(assets,s,spec_text,source_text):
    # One vehicle file: every non-debug subsystem is linked once; configurations are presets posed on its linked controls.
    asset_name=s['vehicle']['asset']
    path=assets/(asset_name+'.blend')
    coll,c=begin(path,asset_name)
    root_obj=empty(c,'WF_ROOT',ident=s['asset_id'],kind='asset_root')
    root_obj['source_spec']='data/wayfarer_3d.toml'
    root_obj['saved_preset']=s['vehicle']['saved_preset']
    root_obj['configurations']=buildable_configurations(s)
    for name in SUBSYSTEMS:
        # A disabled hull is still built (never stale) but not linked.
        if name in HULL_FAMILY and not s['hull']['enabled']:continue
        if name in DEBUG_FAMILY or name in RING_FAMILY:continue
        # One propulsion representation in the ship (owner brief 2026-11-14): the other one is still built (reproducible), never linked.
        if name in PROPULSION_FAMILY and name!=vertex_cluster.propulsion_asset(s)[3:]:continue
        obj=link_instance(c,assets/f'subsystems/WF_{name}.blend',f'WF_{name}',f'Assembly_{name}',ident=f'WF.SUBSYSTEM.{name}')
        obj.parent=root_obj
    human_reference(c,s)
    entry_guides(c,s)
    hero_cameras(c,s)
    rig(c,s,root_obj)
    organize(c)
    import bpy
    bpy.context.scene['configuration']=s['vehicle']['saved_preset']
    bpy.context.scene.render.fps=24
    bpy.context.scene.frame_end=361
    bpy.context.scene.frame_set(1)
    save(path,coll,spec_text,source_text)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--target',default='all')
    parser.add_argument('--rebind',action='store_true',help='DETAIL_* target only: accept hand-authored detail reviewed against a changed anchor')
    parser.add_argument('--reuse',action='store_true',help='keep an asset whose recorded inputs (code, data, Blender) and saved file are unchanged')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    build(args.root.resolve(),args.target,args.rebind,args.reuse)
