const find = id => document.getElementById(id)
const canvas = document.querySelector('canvas'), ctx = canvas.getContext('2d')
const navy = '#193a43', teal = '#167266', orange = '#f29347', skin = '#eeaf80'
ctx.scale(2,2)
ctx.lineCap = ctx.lineJoin = 'round'

function disk(x,y,r,color,h=r) {
  ctx.fillStyle=color
  ctx.beginPath()
  ctx.ellipse(x,y,r,h,0,0,Math.PI*2)
  ctx.fill()
}
function stroke(points,width,color) {
  ctx.strokeStyle=color
  ctx.lineWidth=width
  ctx.beginPath()
  points.forEach(({x,y})=>ctx.lineTo(x,y))
  ctx.stroke()
}
function line(a,b,x,y,w,c) { stroke([{x:a,y:b},{x,y}],w,c) }

let clip = 7, position = 0, last = 0, previous
let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches
const controls = Iris.actions.map((name,i)=>{
  const button = document.createElement('button')
  button.textContent = name
  button.onclick = ()=>{ clip=i; position=0; previous=null; render() }
  document.querySelector('nav').append(button)
  return button
})

function render() {
  const s = Iris.pose(clip, position)
  const {neck:n, hip:h, turn} = s
  controls.forEach((b,i)=>b.setAttribute('aria-pressed', String(i === clip)))
  find('seek').value = Math.round(position*1000)
  find('play').textContent = playing ? 'Pause' : 'Play'
  ctx.clearRect(0,0,640,400)
  disk(472,91,42,'#fff2bf')
  for (let j=0;j<2;j++) for (let i=0;i<9;i++) {
    disk(i*93-j*50,345,115,j?'#a8c8af':'#c8dbbd',80+j*10+54*Math.cos(i*2+j))
  }
  ctx.fillStyle='#f3deac'
  ctx.fillRect(0,343,640,57)
  disk(h.x,345,90,'#d1bc8f',7)
  if (s.chair) {
    for (const x of [222,278]) line(x,299,x,339,9,navy)
    line(211,296,287,296,13,'#8d5738')
  }
  const back = turn >= 0 ? 0 : 1, front = 1-back
  function limb(link, color, leg) {
    stroke([link.root,link.joint,link.end],leg?19:15,navy)
    stroke([link.root,link.joint,link.end],leg?15:11,color)
    const {x,y} = link.end
    if (leg) line(x-4,y,x+11*turn,y,15,navy)
    else disk(x,y,9,skin)
  }
  limb(s.arms[back], '#235451',false)
  limb(s.legs[back], '#375363',true)
  limb(s.legs[front], '#416e80',true)
  stroke([h,n],52,navy)
  stroke([h,n],46,teal)
  stroke([{x:n.x-16*turn,y:n.y+4},{x:h.x+15*turn,y:h.y-4}],6,orange)
  disk(n.x,n.y-29,34,navy)
  disk(n.x+6*turn,n.y-26,27,skin,25)
  disk(n.x-23*turn,n.y-26,8,skin)
  disk(n.x+17*turn,n.y-28,3,navy,s.blink?1:5)
  line(n.x+9*turn,n.y-15,n.x+15*turn,n.y-16,2,navy)
  disk(n.x,n.y-50,34,teal,19)
  disk(n.x-12*turn,n.y-69,8,orange)
  line(n.x-30,n.y-42,n.x+30,n.y-42,12,orange)
  line(n.x-16,n.y-1,n.x+17,n.y,13,'#c65436')
  limb(s.arms[front],teal,false)
  if (s.parcel) {
    const {x,y}=s.parcel
    disk(x,y,32,'rgba(255,227,123,.42)')
    line(x,y-12,x,y+10,15,navy)
    disk(x,y,14,orange)
    disk(x,y,9,'#fff4b3')
  }
  if (find('bones').checked) {
    for (const {root,joint,end} of [...s.arms,...s.legs]) {
      stroke([root,joint,end],2,'#ffe894')
      for (const point of [root,joint,end]) disk(point.x,point.y,4,'#fff9cb')
    }
  }
  const slip = Math.max(...s.legs.map((leg,i)=>leg.contact && previous?.legs[i].contact
    ? Math.abs(leg.end.x-previous.legs[i].end.x) : 0))
  find('angle').textContent = 'Knees  ' + s.legs.map(l=>Math.round(l.degrees)+'°').join(' / ')
  find('slip').textContent = 'Stance drift  ' + slip.toFixed(3) + ' px'
  find('contact').textContent = 'Ground error  ' + Math.max(...s.legs.filter(l=>l.contact).map(l=>Math.abs(l.end.y-335))).toFixed(3)+' px'
  previous=s
}
find('play').onclick=()=>{playing=!playing;render()}
find('bones').onchange=render
find('seek').oninput=e=>{playing=false;position=e.target.value/1000;previous=null;render()}
find('save').onclick=()=>{
  const link=document.createElement('a')
  link.href=canvas.toDataURL('image/png')
  link.download='iris-'+clip+'-'+find('seek').value+'.png'
  link.click()
}
function frame(now) {
  if (playing) {
    position+=Math.min(50,now-last)/(clip===7?10500:clip===1?1600:2800)
    if (position>1) {position=0;previous=null}
    render()
  }
  last=now
  requestAnimationFrame(frame)
}
render()
requestAnimationFrame(frame)
