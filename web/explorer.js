"use strict";
const db = JSON.parse(document.getElementById("catalog-data").textContent);
// Build the controls off-screen so a failed startup leaves the readable report in place.
const explorer = document.createElement("div");
explorer.append(document.getElementById("interactive-template").content.cloneNode(true));
const $ = (id) => explorer.querySelector("#" + id);
const el = (tag, text) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
};
const px = (size) => size ? size.join(" × ") : "Unknown";
const ratio = ([w,h]) => {
  let a=w,b=h;
  while(b) [a,b]=[b,a%b];
  return (w/a)+":"+(h/a);
};
const nameOf = (d) => d.name.replace(/^(Anbernic|Retroid|BATLEXP) /,"").replace(" (six-button)","");
const pick = {system:db.systems[0].id, device:db.devices[0].id, view:null, profile:null};
const groups = new Map();
for(const s of db.systems){
  const group = s.kind === "arcade" ? "Arcade games" : "Consoles & handhelds";
  if(!groups.has(group)){
    const optgroup=el("optgroup"); optgroup.label=group;
    $("system").append(optgroup); groups.set(group,optgroup);
  }
  groups.get(group).append(new Option(s.name,s.id));
}
$("scope").textContent=db.devices.length+" owned handhelds · "+db.systems.length+" system and game comparisons";
$("system").onchange=()=>{pick.system=$("system").value;pick.view=null;pick.profile=null;render();};
$("pattern").onclick=()=>{
  const on=$("pattern").getAttribute("aria-pressed")!=="true";
  $("pattern").setAttribute("aria-pressed",String(on));
  $("active").classList.toggle("test",on);
  render();
};
function position(node, size, panel){
  node.hidden=!size || size[0]<=0 || size[1]<=0;
  if(!node.hidden){
    node.style.width=100*size[0]/panel[0]+"%";
    node.style.height=100*size[1]/panel[1]+"%";
  }
}
function paintLandscape(){
  // Original pixel landscape used as a legible viewport sample in every display mode.
  const c=$("landscape").getContext("2d");c.imageSmoothingEnabled=false;
  const rect=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h);};
  const sky=["#f39d72","#f6ad7a","#f7bd86","#f7c98e","#f5d69d"];
  sky.forEach((color,i)=>rect(0,i*19,240,19,color));
  for(let y=-18;y<=18;y++){const dx=Math.floor(Math.sqrt(18*18-y*y));rect(153-dx,43+y,2*dx+1,1,"#ffeab2");}
  [[13,23,23],[27,21,10],[72,36,13],[82,34,8],[168,24,16],[188,46,29],[200,43,9]].forEach(([x,y,w])=>rect(x,y,w,1,"#ffdfaa"));
  function ridge(points,color){
    for(let i=1;i<points.length;i++){
      const [a,b]=points[i-1],[x,y]=points[i];
      for(let k=a;k<x;k++){const h=Math.round(b+(y-b)*(k-a)/(x-a));rect(k,h,1,112-h,color);}
    }
  }
  ridge([[0,80],[30,59],[40,65],[66,46],[79,61],[96,55],[117,74],[138,56],[151,64],[169,46],[188,68],[204,51],[225,65],[240,56]],"#c17b69");
  ridge([[0,84],[22,73],[41,82],[66,61],[80,77],[93,70],[120,87],[142,73],[160,82],[188,61],[204,79],[219,72],[240,83]],"#966f61");
  ridge([[0,92],[20,81],[42,88],[58,76],[81,90],[103,78],[134,98],[168,79],[188,88],[211,74],[240,89]],"#617c6d");
  rect(0,98,240,62,"#8fae91");rect(0,101,240,2,"#b7c396");
  function rng(i){const n=Math.sin(i*12.9898+78.233)*43758.5453;return n-Math.floor(n);}
  for(let i=0;i<233;i++){
    const x=Math.floor(rng(i+347)*240),y=100+Math.floor(rng(i+833)*60);
    rect(x,y,2+Math.round(rng(i+102)*13),1,Math.abs(x-151)<(y-85)*0.86 ? "#d7c699" : (i%2?"#72968a":"#a9bb93"));
  }
  function tree(x,y,h,color){
    rect(x,y-h,1,h,color);
    for(let i=1;i<=3;i++){
      const top=Math.floor(y-h+(i-1)*h*.19),end=Math.floor(y-h+i*h*.26);
      for(let yy=top;yy<=end;yy++){const half=Math.floor((yy-top)*.53);rect(x-half,yy,half*2+1,1,color);}
    }
  }
  for(let x=0;x<240;x++){
    const y=96+Math.floor(3*Math.sin(x*.044));
    if(x<73 || x>173){rect(x,y,1,5,"#506f60"); if(x%3===0)tree(x,y,4+Math.floor(rng(x+5)*6),"#506f60");}
  }
  for(let x=0;x<90;x++){
    const y=108+Math.floor(x*.32+2*Math.sin(x*.15));
    rect(x,y,1,Math.ceil(12*(1-x/90)),"#3b6858");
    if(x%4===0)tree(x,y,7+Math.floor(rng(x)*16),"#386758");
  }
  for(let x=0;x<240;x++){
    const y=155+Math.round(3*Math.sin(x*.06))-Math.max(0,Math.round((x-175)*.22));
    rect(x,y,1,160-y,"#214c44");
    if(x>178 && x%4===0)tree(x,y,10+Math.floor(rng(x)*27),"#214c44");
    if(x<38 && x%5===0)tree(x,y,6+Math.floor(rng(x)*17),"#214c44");
  }
}
paintLandscape();
function fact(label,value){
  const row=el("div");row.append(el("dt",label),el("dd",value));$("detail-list").append(row);
}
function actionButton(label,pressed,onClick){
  const b=el("button",label);b.type="button";b.setAttribute("aria-pressed",String(pressed));b.onclick=onClick;return b;
}
function fillPct(view,d){
  return 100*view.active[0]*view.active[1]/(d.panel_px[0]*d.panel_px[1]);
}
function pc(n){return Number(n.toFixed(1))+"%";}
function renderFleet(s){
  const oldFocus=document.activeElement?.dataset.device;
  $("devices").replaceChildren();
  for(const d of db.devices){
    const r=s.results[d.id], v=r.views[pick.view], selected=pick.device===d.id;
    const b=actionButton("",selected,()=>{
      pick.device=d.id;pick.profile=null;render();
    });b.className="card";b.dataset.device=d.id;
    const wrap=el("span"),mini=el("span"),picture=el("i");
    wrap.className="mini-wrap";mini.className="mini";
    mini.style.setProperty("--ratio",d.panel_px[0]/d.panel_px[1]);
    if(v){position(picture,v.active,d.panel_px);} else {picture.hidden=true;}
    mini.append(picture);wrap.append(mini);
    const info=r.gate==="excluded"?"Screen excluded" : v?pc(fillPct(v,d))+" panel area" : "Screen count passes";
    b.append(wrap,el("b",nameOf(d)),el("small",info));$("devices").append(b);
    if(oldFocus===d.id)b.focus({preventScroll:true});
  }
}
const profileNames={"esde-android":"Android","esde-linux":"Linux desktop","esde-linuxarm":"Linux AArch64","esde-macos":"macOS","esde-windows":"Windows"};
function renderEvidence(s,d){
  $("evidence-context").textContent=s.name+" · "+nameOf(d);
  const observations=db.routes.filter(r=>r.entity===s.id);
  const profiles=[...new Set(observations.map(r=>r.frontend_profile))];
  if(pick.profile===null)pick.profile=d.frontend==="ES-DE"&&d.os==="Android"&&profiles.includes("esde-android")?"esde-android":"";
  const fromProfile=observations.filter(r=>r.frontend_profile===pick.profile);
  const routeBox=$("routes");routeBox.replaceChildren();
  $("routes-note").textContent=profiles.length ? (d.frontend==="ES-DE" && d.os==="Android" ?
    "ES-DE configuration records document available launch commands. Installed builds and gameplay are unverified." :
    "This handheld’s installed launcher is unaudited. Explore ES-DE’s upstream profiles below.") :
    "No launcher observations for this selection are included in this comparison.";
  if(profiles.length){
    const label=el("label","ES-DE source profile");label.className="field route-field";
    const select=el("select"); select.id="profile";select.append(new Option("Select profile",""));
    for(const p of profiles)select.append(new Option(profileNames[p]||p,p));select.value=pick.profile;
    select.onchange=()=>{pick.profile=select.value;renderEvidence(s,d);$("profile").focus({preventScroll:true});};label.append(select);routeBox.append(label);
    for(const [form,title] of [["libretro_core","RetroArch core routes"],["standalone","Standalone launch routes"]]){
      const group=fromProfile.filter(r=>r.form===form),listed=group.filter(r=>r.frontend_route==="listed");
      if(!group.length)continue;
      const details=el("details");details.append(el("summary",title+" · "+listed.length+" listed"));
      if(listed.length)details.append(el("p",listed.map(r=>r.launcher_label).join(", ")));
      const other=group.filter(r=>r.frontend_route!=="listed");
      if(other.length)details.append(el("p",other.map(r=>r.lookup_label+" ("+r.frontend_route+")").join(", ")));
      routeBox.append(details);
    }
  }
  $("checks").textContent="The manufacturer or board definition supplies the panel dimensions. On-device controls and performance still need a gameplay test.";
  const ids=[...new Set([...s.evidence,...d.evidence,...(pick.profile?[pick.profile]:[])].map(x=>x.split("#")[0]))];
  $("sources").replaceChildren();
  for(const key of ids){
    const ref=db.sources[key]; if(!ref)continue;
    const li=el("li"),desc=ref.description || (profileNames[key]?"ES-DE · "+profileNames[key]:"") || ref.path || "MAME machine definitions";
    if(ref.url && /^https?:\/\//.test(ref.url)){
      const a=el("a",desc);a.href=ref.url;a.target="_blank";a.rel="noopener noreferrer";li.append(a);
    }else li.textContent=desc;
    $("sources").append(li);
  }
}
function render(){
  const s=db.systems.find(x=>x.id===pick.system),d=db.devices.find(x=>x.id===pick.device);
  const r=s.results[d.id],vkeys=Object.keys(r.views);
  if(!vkeys.includes(pick.view))pick.view=vkeys[0]||null;
  const view=r.views[pick.view],excluded=r.gate==="excluded",panel=d.panel_px;
  const assignment=db.assignments.find(a=>a.entity===s.id&&a.device===d.id);
  $("device-name").textContent=d.name;$("device-os").textContent=d.os+(d.frontend?" · "+d.frontend:"");
  $("mode").textContent=s.name+(s.mode?" · "+s.mode.mode:"");
  $("status").textContent=excluded?"Screen excluded":assignment?.proposed_state==="primary"?"Primary candidate":r.gate==="pass"?"Screen count passes":"Screen count unknown";
  $("status").classList.toggle("excluded",excluded);
  $("panel").style.setProperty("--ratio",panel[0]/panel[1]);$("panel-aspect").textContent=ratio(panel)+" panel";
  position($("aperture"),view?.frame,panel);position($("active"),view?.active,panel);
  $("gate-icon").hidden=!!view;$("gate-icon").textContent=excluded?"×":"?";
  $("pattern").hidden=!view;
  $("diagram-caption").textContent=excluded?"Two physical screens required":view?.frame?"Dashed line · CRT reference frame":view?($("active").classList.contains("test")?"Calibration grid · full-panel viewport":"Illustrative image · full-panel viewport"):"Cabinet display geometry unaudited";
  $("stage").setAttribute("aria-label",d.name+", "+px(panel)+" panel. "+(view?px(view.active)+" active image.":$("diagram-caption").textContent));
  $("metric-a").textContent=view?pc(fillPct(view,d)):d.physical_screens;
  $("metric-a-label").textContent=view?"Panel area used":"Physical screens available";
  $("metric-b").textContent=view?(view.scale!=null?view.scale+"×":(view.frame?"4:3":ratio(s.mode.active_dar))):s.screens;
  $("metric-b-label").textContent=view?(view.scale!=null?(view.frame?"Whole scanline scale":"Integer scale"):(view.frame?"Reference frame":"Active aspect")):"Physical screens required";
  $("detail-list").replaceChildren();fact("Device panel",px(panel)+" px");
  if(view){
    fact("Active image",px(view.active)+" px");
    if(view.frame)fact("CRT reference frame",px(view.frame)+" px");
    fact("Original raster",px(s.mode.raster_px)+" px");
    if(view.frame)fact("Pixel aspect · active aspect",s.mode.par.join(":")+" PAR · "+s.mode.active_dar.join(":")+" DAR");
  }else if(s.machine){
    fact("Original displays",s.machine.displays.map(x=>x.width+" × "+x.height+" / "+x.rotate+"°").join(" + "));
    const controls=[...new Set(s.machine.controls.map(c=>(c.ways?c.ways+"-way ":"")+c.type+(c.buttons?" · "+c.buttons+" buttons":"")))];
    fact("Cabinet controls",controls.join(", "));
  }else fact("Display requirement",s.screens+" independent screens");
  const oldView=document.activeElement?.dataset.view;
  $("views").replaceChildren();
  for(const key of vkeys){
    const b=actionButton(key,key===pick.view,()=>{pick.view=key;render();});
    b.dataset.view=key;$("views").append(b);if(oldView===key)b.focus({preventScroll:true});
  }
  const buttons=s.machine?Math.max(0,...s.machine.controls.map(c=>Number(c.buttons||0))):0;
  $("result-note").textContent=excluded?"Reserved for a device with two independent physical displays.":
    s.machine?(buttons ? ("This title uses "+buttons+" action buttons. "+(d.controls.face_buttons!=null?d.controls.face_buttons+" face buttons available. ":"")+"Verify the bindings on the device."):"Verify four-way input and diagonal handling on this device.") :
    s.mode?.region==="NTSC"?"Border is included in the 4:3 reference frame. Actual CRT overscan varies.":
    (pick.view==="Integer scale"?"Whole source pixels, centered with no crop.":"Proportional scaling fills the largest available rectangle.");
  renderFleet(s);renderEvidence(s,d);
}
render();
document.getElementById("explorer").replaceChildren(explorer);
document.getElementById("evidence-link").href = "#evidence";
