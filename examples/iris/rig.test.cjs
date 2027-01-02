const {test} = require('node:test')
const assert = require('node:assert/strict')
const {actions, pose, solve} = require('./rig.js')
const distance = (p, q) => Math.hypot(p.x - q.x, p.y - q.y)
for (const [id, name] of actions.entries()) test(name, () => {
  let previous
  for (let frame = 0; frame <= 240; frame++) {
    const state = pose(id, frame / 240)
    for (const link of [...state.legs, ...state.arms]) {
      const l = state.legs.includes(link) ? 58 : 42
      assert.ok(Math.abs(distance(link.root, link.joint) - l) < 1e-7)
      assert.ok(Math.abs(distance(link.joint, link.end) - l) < 1e-7)
      assert.ok(link.degrees >= 7.999 && link.degrees <= 148.001)
      assert.ok(link.error < .01, name + ' at ' + frame + ' residual ' + link.error)
    }
    assert.ok(state.legs.some(leg => leg.contact))
    state.legs.forEach((leg,i) => {
      if (leg.contact && previous?.legs[i].contact) assert.ok(distance(leg.end, previous.legs[i].end) < .01)
    })
    previous = state
  }
})
test('unreachable target stays bounded', () => {
  const reach = solve({x:0,y:0}, {x:999,y:0}, 10, 1)
  assert.ok(reach.error > 979)
})
