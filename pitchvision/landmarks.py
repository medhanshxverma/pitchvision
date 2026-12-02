"""Local coordinate picker rendered inside Streamlit's component iframe."""

import base64


def picker(jpeg):
    src = base64.b64encode(jpeg).decode()
    return (
        """<style>body{margin:0;color:#dcebe4;font:14px system-ui}canvas{max-width:100%;max-height:340px;cursor:crosshair}button{color:white;background:#244437;padding:4px 10px;border:1px solid #486352;border-radius:4px}output{margin:6px}</style>
    <canvas aria-label="Click field landmarks"></canvas><div><button>Undo last point</button><output>Click each landmark to read its pixel coordinates.</output></div>
    <script>const img=new Image(),canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d'),out=document.querySelector('output'),pts=[];
    function render(){ctx.drawImage(img,0,0);ctx.font='24px sans-serif';pts.forEach(([x,y],i)=>{ctx.strokeStyle='#ffee56';ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,7,0,Math.PI*2);ctx.stroke();ctx.fillStyle='#ffee56';ctx.fillText(i+1,x+10,y-8)});out.textContent=pts.map(([x,y],i)=>(i+1)+'. ('+x+', '+y+')').join('   ')}
    img.onload=()=>{canvas.width=img.width;canvas.height=img.height;render()};canvas.onclick=e=>{const r=canvas.getBoundingClientRect();pts.push([Math.round((e.clientX-r.left)*canvas.width/r.width),Math.round((e.clientY-r.top)*canvas.height/r.height)]);render()};document.querySelector('button').onclick=()=>{pts.pop();render()};img.src='data:image/jpeg;base64,"""
        + src
        + "';</script>"
    )
