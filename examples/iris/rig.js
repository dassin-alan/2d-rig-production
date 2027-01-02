// Iris, a courier. Screen coordinates in pixels, positive y points down.
const Iris = (() => {
  const actions = ['Idle', 'Walk', 'Turn', 'Squat', 'Pick up', 'Sit & rise', 'Carry', 'Sequence']
  const pi = Math.PI
  const clamp = x => Math.max(0, Math.min(1, x))
  const ease = x => clamp(x) ** 2 * (3 - 2 * clamp(x))
  const pulse = t => Math.sin(t * pi) ** 2

  function solve(root, target, length, side) {
    const dx = target.x - root.x, dy = target.y - root.y
    const dist = Math.hypot(dx, dy)
    // Equal links. Clamp flexion to 8–148 degrees and report residuals honestly.
    const angle = Math.atan2(dy, dx)
    const half = Math.min(74 * pi / 180, Math.max(4 * pi / 180, Math.acos(clamp(dist / (2 * length)))))
    const extend = (p, a) => ({x:p.x + length * Math.cos(a), y:p.y + length * Math.sin(a)})
    const joint = extend(root, angle - side * half)
    const end = extend(joint, angle + side * half)
    return {root, joint, end, degrees:half * 360 / pi, error:Math.hypot(end.x - target.x, end.y - target.y)}
  }

  function pose(action, phase) {
    let t = clamp(phase)
    const sequence = action === 7
    if (action === 7) {
      const segments = [0, 3, 4, 6, 6]
      const section = Math.min(segments.length - 1, Math.floor(t * segments.length))
      action = segments[section]
      t = t * segments.length - section
    }
    const p = pulse(t), wave = Math.sin(2 * pi * t)
    const stride = action === 1 ? 1 : 0
    const bend = [0, 0, 0, 46, 55, 46, 0][action] * p
    const turn = action === 2 ? Math.cos(2 * pi * t) : 1
    const pick = action === 4 ? p : 0
    const sit = action === 5 ? p : 0
    const carry = action === 6 ? p : 0
    const x = 296 + stride * 88 * (t - .5)
    const hip = {x:x - 26 * sit - 6 * pick, y:232 + bend + 3 * pulse(2*t) - stride * 2 * pulse(2*t)}
    const neck = {x:hip.x + 36 * pick + 7 * sit + 3 * wave, y:hip.y - 66 + 24 * pick}
    const legs = [], arms = []
    for (const i of [0, 1]) {
      const sign = 2 * i - 1
      const swing = clamp((t - i / 2) * 2)
      const foot = {x:296 + sign * 13 + stride * (88 * ease(swing) - 44),
                    y:335 - stride * 21 * pulse(swing)}
      const leg = solve({x:hip.x + sign * 9, y:hip.y}, foot, 58, 1)
      legs.push({...leg, foot, contact:foot.y > 334.999})
      const shoulder = {x:neck.x + sign * 17, y:neck.y + 10}
      const target = {x:shoulder.x + sign * 15 + stride * sign * wave * 27,
                      y:shoulder.y + 65 + 3 * wave}
      if (i === 1) {
        const grasp = pick + carry
        target.x += (358 - target.x) * grasp
        target.y += ((carry ? 201 : shoulder.y + 63) - target.y) * grasp
      }
      arms.push(solve(shoulder, target, 42, -1))
    }
    const hand = arms[1].end
    const parcel = action === 6 || (action === 4 && t >= .5)
      ? {x:hand.x, y:hand.y + 9} : (sequence || action === 4 ? {x:358, y:327} : null)
    return {legs, arms, neck, hip, turn, parcel, blink:pulse(t * 2) > .988, chair:action === 5}
  }
  return {actions, solve, pose}
})()
if (typeof module !== 'undefined') module.exports = Iris
