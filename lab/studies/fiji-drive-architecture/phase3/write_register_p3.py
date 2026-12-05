"""Write phase3/register_proposals_p3.toml from results/fda3.json: the FDA Phase III technology-delta proposals in the brief's 15-field
record (section 16). PROPOSED only: nothing here is applied to data/technology_register.toml."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
O = json.loads((HERE/'results/fda3.json').read_text())
FIELDS = [('requirement', 'functional_requirement'), ('principles', 'established_principles'), ('today', 'contemporary_capability'),
          ('limit', 'calculated_limitation'), ('required', 'required_fictional_capability'), ('factor', 'improvement_factor'),
          ('mechanism', 'proposed_mechanism'), ('mechanism', 'required_properties'), ('energy', 'energy_momentum'), ('thermal', 'thermal_consequences'),
          ('structural', 'structural_consequences'), ('depends', 'dependencies'), ('failure', 'failure_behaviour'), ('model', 'modelling_representation'),
          ('uncertainty', 'remaining_uncertainty')]
out = ['# FDA Phase III technology-delta proposals (PROPOSED, Track F). Not applied to data/technology_register.toml; the owner decides.',
       '# 15-field record of the Phase III brief, section 16. Values: phase3/results/fda3.json (inputs hash ' + O['inputs_hash'] + ').',
       '# Classes: established technology / advanced extrapolation / speculative future engineering / explicit fictional premise.', '']
for p in O['proposals']:
    out += ['[[technology]]', f'id = {json.dumps(p["id"])}', f'name = {json.dumps(p["name"])}', 'status = "PROPOSED"', f'class = {json.dumps(p["klass"])}']
    for i, (k, name) in enumerate(FIELDS, 1):
        v = p.get(k, '')
        if name == 'required_properties':
            v = p.get('properties', p['required'])
        out.append(f'f{i:02d}_{name} = {json.dumps(v)}')
    out.append('')
(HERE/'register_proposals_p3.toml').write_text('\n'.join(out))
import tomllib
print(len(tomllib.loads((HERE/'register_proposals_p3.toml').read_text())['technology']), 'entries')
