"use strict";
const groundView = new URLSearchParams(location.search).get("clip") === "ground";
const data = groundView ? window.GROUND : window.PREVIEW;
const byId = id => document.getElementById(id);
const video = byId("video"), boxes = byId("boxes"), field = byId("field");
const player = byId("player"), seek = byId("seek");
seek.max = data.frames - 1;
byId(groundView ? "groundLink" : "overheadLink").setAttribute("aria-current","page");
if (groundView) {
  byId("clipTitle").textContent = "Tracking through a pan.";
  byId("clipIntro").textContent = "Follow a track through 12 seconds of ground-level training. The camera follows the play, so a changing image position reflects both player and camera movement.";
  byId("mapNote").textContent = "Image-space footpoints, scaled to the video bounds. The camera moves. Occupancy shows observations through the current frame.";
  byId("modelInfo").textContent = "Precomputed YOLOv8s + BoT-SORT · 12 sampled frames/s";
  video.poster = "ground.jpg";
}
function position(row) {
  return groundView ? [(row[2]+row[4])/(2*data.width),row[5]/data.height] : [row[8],row[9]];
}
const groups = new Map(), frames = Array.from({length: data.frames}, () => []);
for (const row of data.rows) {
  const id = row[1];
  if (!groups.has(id)) groups.set(id, []);
  groups.get(id).push(row);
  frames[row[0]].push(row);
}
for (const [id, rows] of [...groups].sort((a,b) => b[1].length - a[1].length)) {
  player.add(new Option("Track " + id + " · " + rows.length + " frames", id));
}
function current() {
  return Math.min(data.frames - 1, Math.floor(video.currentTime * data.fps + 0.0001));
}
function draw() {
  const frame = current(), selected = player.value;
  const ctx = boxes.getContext("2d"), map = field.getContext("2d");
  const w = field.width, h = field.height;
  const mx = x => 12 + (w - 24) * x, my = y => 12 + (h - 24) * y;
  ctx.clearRect(0, 0, boxes.width, boxes.height);
  map.fillStyle = "#163d30"; map.fillRect(0,0,w,h);
  map.strokeStyle = "#6b8e77"; map.lineWidth = 2;
  map.strokeRect(12,12,w-24,h-24);
  for (const x of (groundView ? [] : [.14,.86])) {
    map.beginPath(); map.moveTo(mx(x),my(.43)); map.lineTo(mx(x),my(.57)); map.stroke();
  }
  if (byId("heat").checked) {
    const bins = new Uint16Array(32*20);
    for (const r of selected ? groups.get(selected) : data.rows) {
      if (r[0]>frame) continue;
      const [x,y]=position(r);
      if (x==null || y==null || x<0 || y<0 || x>1 || y>1) continue;
      bins[Math.min(19,Math.floor(y*20))*32+Math.min(31,Math.floor(x*32))]++;
    }
    const peak=Math.max(...bins,1);
    bins.forEach((n,i)=>{
      if (!n) return;
      map.fillStyle="rgba(255,190,94,"+(.12+.7*n/peak)+")";
      map.fillRect(mx((i%32)/32),my(Math.floor(i/32)/20),(w-24)/32,(h-24)/20);
    });
  }
  if (selected) {
    const history = groups.get(selected).filter(r=>r[0]<=frame && position(r).every(v=>v!=null));
    map.beginPath(); map.strokeStyle = "#dbfa78"; let last = -2;
    for (const r of history) {
      if (r[0] !== last+1) map.moveTo(mx(position(r)[0]),my(position(r)[1]));
      else map.lineTo(mx(position(r)[0]),my(position(r)[1]));
      last = r[0];
    }
    map.stroke();
  }
  for (const r of frames[frame]) {
    const color = selected===r[1] ? "#e1ff72" : r[7]==="A" ? "#ffb49b" : r[7]==="B" ? "#99d9ff" : "white";
    ctx.globalAlpha = map.globalAlpha = selected && selected!==r[1] ? .35 : 1;
    ctx.strokeStyle=color; ctx.lineWidth=3;ctx.strokeRect(r[2],r[3],r[4]-r[2],r[5]-r[3]);
    ctx.fillStyle="#102219";ctx.fillRect(r[2]-1,r[3]-20,50,19);
    ctx.fillStyle=color;ctx.font="bold 16px sans-serif";ctx.fillText(r[1],r[2]+2,r[3]-5);
    if (position(r).every(v=>v!=null)) {
      map.fillStyle=color;map.beginPath();map.arc(mx(position(r)[0]),my(position(r)[1]),6,0,Math.PI*2);map.fill();
    }
  }
  ctx.globalAlpha=map.globalAlpha=1;
  const view = selected ? groups.get(selected) : null;
  byId("coverage").textContent = view ? ("Seen on "+view.length+" of "+data.frames+" frames ("+Math.round(100*view.length/data.frames)+"%). "+(frames[frame].some(r=>r[1]===selected)?"Visible now.":"No box on this frame.")) : frames[frame].length+" people detected on this frame.";
  byId("time").value=(frame/data.fps).toFixed(2)+" s"; seek.value=frame;
}
function refresh(){draw();if(!video.paused&&!video.ended)requestAnimationFrame(refresh);}
video.onplay=()=>{byId("play").textContent="Pause";refresh();};
video.onpause=()=>{byId("play").textContent="Play";draw();};
video.onseeked=video.onloadeddata=draw;
byId("play").onclick=async()=>{if(video.paused){try{await video.play();}catch{byId("coverage").textContent="Playback needs a browser with H.264 support.";}}else video.pause();};
seek.oninput=()=>{const t=Number(seek.value)/data.fps;video.pause();video.currentTime=t;};
player.onchange=draw;
byId("heat").onchange=draw;
boxes.onclick=event=>{
  const rect=boxes.getBoundingClientRect(),x=(event.clientX-rect.left)*data.width/rect.width,y=(event.clientY-rect.top)*data.height/rect.height;
  const hit=frames[current()].filter(r=>x>=r[2]-5&&x<=r[4]+5&&y>=r[3]-5&&y<=r[5]+5).sort((a,b)=>b[6]-a[6])[0];
  if(hit){player.value=hit[1];draw();}
};
byId("counts").textContent=data.rows.length+" observed boxes / "+data.frames+" frames";
draw();

if (location.hostname === "medhanshxverma.github.io" && location.pathname.startsWith("/pitchvision/")) {
  const link = document.createElement("a");
  link.href = "https://github.com/medhanshxverma/pitchvision/tree/main/site";
  link.textContent = "Source code";
  byId("repo").append(" · ", link);
}

async function loadClip() {
  const path = groundView ? "ground.mp4" : "overhead.mp4";
  if (location.protocol === "file:") {
    video.src = path;
    return;
  }
  // This small preview also supports static servers that ignore byte-range requests.
  try {
    const response = await fetch(path);
    if (!response.ok) throw new Error("Clip unavailable");
    const objectURL = URL.createObjectURL(await response.blob());
    video.src = objectURL;
    window.addEventListener("unload", () => URL.revokeObjectURL(objectURL), {once:true});
  } catch {
    video.src = path;
  }
}
loadClip();
