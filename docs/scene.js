/* 3D view of invoices in three lanes, drawn on a 2D canvas with a hand-written
   perspective projection. No library. Every dot is one invoice from the run. */
(function(){
const c=document.getElementById('scene'),x=c.getContext('2d');
const RM=matchMedia('(prefers-reduced-motion: reduce)');
let W=0,H=0,D=1,yaw=-0.2,pitch=0.62,userYaw=0,drag=null,time=0,raf=0,lastT=0;
const CY='#2FD9FF',PK='#FF4FD8',VI='#9D7BFF',INK='#EAF6FF',SOFT='#A9B8CC',GR='#6B7A99';
const LZ=[-210,0,210],X0=-340,XG=0,X1=340;
let st={names:['','',''],subs:['','',''],strength:0,away:false},parts=[],hot=[0,0,0],bad=[0,0,0],held=[0,0,0],paidBad=[0,0,0];
function size(){D=Math.min(window.devicePixelRatio||1,2);W=c.clientWidth;H=c.clientHeight;c.width=W*D;c.height=H*D}
function proj(p){const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const X=p[0]*cy+p[2]*sy,z=-p[0]*sy+p[2]*cy,Y=p[1]*cp-z*sp,Z=p[1]*sp+z*cp;
  const k=Math.min(W/1200,H/500),f=1150/(1150+Z)*k;return [W/2+(X+120)*f,H/2-Y*f+4,f]}
// items: [{lane, wrong, caught, at (seconds), speed}]
function play(items){parts=[];held=[0,0,0];paidBad=[0,0,0];if(RM.matches){items.forEach(i=>{if(i.caught)held[i.lane]++;else if(i.wrong)paidBad[i.lane]++});draw();return}
  items.forEach(i=>parts.push({lane:i.lane,wrong:i.wrong,caught:i.caught,t:-i.at*i.speed,sp:i.speed,ph:0}))}
function pos(p){const z=LZ[p.lane];if(p.ph===0)return [X0+(XG-X0)*p.t,0,z];if(p.caught)return [XG+46*p.t,64*p.t,z];return [XG+(X1-XG)*p.t,0,z]}
function step(dt){for(let i=0;i<3;i++){hot[i]=Math.max(0,hot[i]-dt*2);bad[i]=Math.max(0,bad[i]-dt*1.1)}
  parts=parts.filter(p=>{p.t+=dt*p.sp;if(p.t<1)return true;if(p.ph===0){p.ph=1;p.t=0;if(p.caught)hot[p.lane]=1;return true}
    if(p.caught)held[p.lane]++;else if(p.wrong){bad[p.lane]=1;paidBad[p.lane]++}return false})}
function line(a,b,col,al,dash,lw){const p=proj(a),q=proj(b);x.globalAlpha=al;x.strokeStyle=col;x.lineWidth=lw||1.3;x.setLineDash(dash||[]);x.beginPath();x.moveTo(p[0],p[1]);x.lineTo(q[0],q[1]);x.stroke();x.setLineDash([]);x.globalAlpha=1}
function ring(ct,r,col,al,lw,dash){x.beginPath();for(let i=0;i<=40;i++){const a=i/40*Math.PI*2,p=proj([ct[0],ct[1]+Math.cos(a)*r,ct[2]+Math.sin(a)*r]);i?x.lineTo(p[0],p[1]):x.moveTo(p[0],p[1])}
  x.globalAlpha=Math.min(1,al);x.strokeStyle=col;x.lineWidth=lw;x.setLineDash(dash||[]);x.shadowColor=col;x.shadowBlur=al>0.6?12:0;x.stroke();x.setLineDash([]);x.shadowBlur=0;x.globalAlpha=1}
function node(pt,r,col,glow,fill){const p=proj(pt),R=r*p[2];x.shadowColor=col;x.shadowBlur=glow;x.fillStyle=fill||'#0C0C18';x.strokeStyle=col;x.lineWidth=2;x.beginPath();x.arc(p[0],p[1],R,0,7);x.fill();x.stroke();x.shadowBlur=0;return [p[0],p[1],R]}
function text(q,t,col,font,align,dy){x.textAlign=align||'center';x.fillStyle=col;x.font=font;x.fillText(t,q[0],q[1]+(dy||0))}
const F1='600 13.5px Figtree, system-ui, sans-serif',F2='500 12px Figtree, system-ui, sans-serif';
function draw(){x.setTransform(D,0,0,D,0,0);x.clearRect(0,0,W,H);
  for(let i=-5;i<=5;i++){line([i*90,-70,-440],[i*90,-70,440],CY,0.07);line([-450,-70,i*88],[450,-70,i*88],CY,0.07)}
  for(let l=0;l<3;l++){const z=LZ[l];line([X0,0,z],[X1,0,z],GR,0.45);
    const gateCol=l===0&&!st.away?INK:VI,on=l===0?(!st.away||st.strength>0):l===2&&st.strength>0;
    ring([XG,0,z],34,on?gateCol:GR,on?(l===2?0.45+0.5*st.strength:0.85)+hot[l]*0.15:0.4,on?2+hot[l]*3:1.3,on?null:[4,6]);
    node([X0,0,z],13,CY,8);const pd=node([X1,0,z],15,bad[l]>0.05?PK:INK,bad[l]>0.05?28:6,bad[l]>0.05?PK:null);
    
    text([pd[0],pd[1]],paidBad[l]?paidBad[l]+' wrong paid':'Paid',paidBad[l]?'#FF7BE3':SOFT,paidBad[l]?F1:F2,'center',pd[2]+18);
    const lp=proj([X0-30,0,z]);text(lp,st.names[l],INK,F1,'right',-2);text(lp,st.subs[l],SOFT,F2,'right',14);
    const g=proj([XG,0,z]);text(g,l===0?(st.away?'A stand-in follows the written process':'A person checks from memory'):l===1?'No check: it was never written down':st.strength>0?'Written rules check':'No written rules yet',l===1||!on?SOFT:l===0&&!st.away?INK:'#B49BFF',F2,'center',46*g[2]+14);if(held[l])text(g,held[l]+' held',l===0&&!st.away?INK:'#B49BFF',F1,'center',46*g[2]+31);}
  parts.forEach(p=>{if(p.t<0)return;const q=proj(pos(p)),col=p.wrong?PK:CY;x.fillStyle=col;x.shadowColor=col;x.shadowBlur=10;x.globalAlpha=p.ph===1&&p.caught?1-p.t*0.5:1;x.beginPath();x.arc(q[0],q[1],(p.wrong?4.6:3.6)*q[2],0,7);x.fill();x.globalAlpha=1;x.shadowBlur=0})}
function frame(ts){const dt=Math.min((ts-lastT)/1000||0,0.05);lastT=ts;time+=dt;if(!drag)yaw=-0.2+userYaw+Math.sin(time*0.2)*0.08;step(dt);draw();raf=requestAnimationFrame(frame)}
function start(){cancelAnimationFrame(raf);size();if(RM.matches){yaw=-0.2+userYaw;draw()}else{lastT=performance.now();raf=requestAnimationFrame(frame)}}
c.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:userYaw};c.setPointerCapture(e.pointerId);c.style.cursor='grabbing'});
c.addEventListener('pointermove',e=>{if(!drag)return;userYaw=drag.y+(e.clientX-drag.x)*0.006;yaw=-0.2+userYaw;if(RM.matches)draw()});
const up=()=>{drag=null;c.style.cursor='grab'};c.addEventListener('pointerup',up);c.addEventListener('pointercancel',up);
window.addEventListener('resize',()=>{size();if(RM.matches)draw()});RM.addEventListener('change',start);
window.scene={play,set(s){Object.assign(st,s);if(RM.matches)draw()},clear(){parts=[];held=[0,0,0];paidBad=[0,0,0];if(RM.matches)draw()}};
if(document.fonts)document.fonts.ready.then(()=>{if(RM.matches)draw()});
start();
})();
