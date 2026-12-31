class_name WfBodyJets
extends WfThrusterJets
## The jets of the astronaut or the drone: the valves its allocator opens, whichever set of nozzles it flies on now.

var body: WfEvaBody
var _laid_out_for: WfAllocator

func _init(of: WfEvaBody) -> void:
	super()
	body = of

func _process(dt: float) -> void:
	if body.alloc != _laid_out_for:
		_laid_out_for = body.alloc
		lay_out(body.alloc.pos, body.alloc.dir)
	for nozzle in open.size():
		open[nozzle] = _open_share(nozzle)
	super(dt)

## The share of what the valve may give now; nothing blows while the body is held or carried.
func _open_share(nozzle: int) -> float:
	if body.held or body.passenger or body.freeze or not body.thrust_enabled:
		return 0.0
	return clampf(body.alloc.duties[nozzle] / body.alloc.strength, 0.0, 1.0)
