(() => {
  let config=null,active=0,current=-1,rotatedAt=Date.now(),first=true,bag=[],requestId=0;
  const layers=[document.getElementById('painting-a'),document.getElementById('painting-b')];
  const clock=document.getElementById('clock'),period=document.getElementById('period');
  const date=document.getElementById('date'),block=document.getElementById('clock-block'),caption=document.getElementById('caption');
  let remembered=null;
  try{remembered=JSON.parse(localStorage.getItem('arte-hora-rotation'));}catch(_){}
  function persist(){try{localStorage.setItem('arte-hora-rotation',JSON.stringify({lastId:config.gallery[current]?.id,bag}));}catch(_){}}
  function refill(){
    const last=config.gallery[current]?.id;bag=config.gallery.map(i=>i.id);
    for(let i=bag.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[bag[i],bag[j]]=[bag[j],bag[i]];}
    if(bag.length>1&&bag[bag.length-1]===last)[bag[0],bag[bag.length-1]]=[bag[bag.length-1],bag[0]];
  }
  function updateCaption(image){
    document.getElementById('art-title').textContent=image.title;
    document.getElementById('art-title').classList.toggle('hidden',!config.showCredit);
    const credit=document.getElementById('art-credit'),license=document.getElementById('art-license');
    credit.textContent=image.credit;credit.href=image.source;
    license.textContent=image.licenseUrl?image.license:'';
    if(image.licenseUrl)license.href=image.licenseUrl;
    caption.classList.toggle('hidden',!config.showCredit&&!image.requiresCredit);
  }
  function showImage(index,manual=false){
    if(!config?.gallery.length)return;
    index=((index%config.gallery.length)+config.gallery.length)%config.gallery.length;
    const image=config.gallery[index],next=first?active:1-active,token=++requestId;
    bag=bag.filter(id=>id!==image.id);
    const preload=new Image();
    preload.onload=()=>{
      if(token!==requestId)return;
      current=config.gallery.findIndex(i=>i.id===image.id);
      layers[next].style.backgroundImage=`url("${image.src}")`;layers[next].style.backgroundPosition=image.position||'center';layers[next].classList.add('visible');
      if(!first)layers[active].classList.remove('visible');active=next;first=false;updateCaption(image);persist();
    };
    preload.onerror=()=>{if(token===requestId)rotatedAt=Date.now()-config.interval*1000+3000;};
    preload.src=image.src;rotatedAt=Date.now();
  }
  function nextImage(){
    if(!config?.gallery.length)return;
    if(!config.randomOrder)return showImage(current+1);
    if(!bag.length)refill();const id=bag.pop(),index=config.gallery.findIndex(i=>i.id===id);
    if(index>=0)showImage(index);
  }
  function tick(){
    const now=new Date(),zone=config?.timezone||'America/Guayaquil';
    const parts=new Intl.DateTimeFormat('es-EC',{timeZone:zone,hour:'2-digit',minute:'2-digit',hour12:config?!config.hour24:false,hourCycle:config?.hour24?'h23':undefined}).formatToParts(now);
    clock.textContent=parts.filter(p=>['hour','minute','literal'].includes(p.type)).map(p=>p.value).join('').trim();
    period.textContent=parts.find(p=>p.type==='dayPeriod')?.value.replaceAll(' ','')||'';
    date.textContent=new Intl.DateTimeFormat('es-EC',{timeZone:zone,weekday:'long',day:'numeric',month:'long'}).format(now);
    document.documentElement.style.setProperty('--nudge',`${Math.floor(now.getMinutes()/10)%3-1}px`);
    if(config?.autoRotate&&Date.now()-rotatedAt>=config.interval*1000)nextImage();
  }
  async function refresh(){
    try{
      const response=await fetch('/api/config',{cache:'no-store'});if(!response.ok)return;
      const next=await response.json(),changed=config&&next.imageRevision!==config.imageRevision;
      const previousId=config?.gallery[current]?.id,initial=!config,galleryChanged=config?.galleryRevision!==next.galleryRevision;
      config=next;
      if(initial){if(Array.isArray(remembered?.bag))bag=remembered.bag;else refill();}
      if(initial||galleryChanged){
        const ids=new Set(config.gallery.map(i=>i.id));bag=bag.filter(id=>ids.has(id));
        if(!initial){const oldIds=new Set(refresh.previousIds||[]);bag.push(...config.gallery.filter(i=>!oldIds.has(i.id)).map(i=>i.id));}
        refresh.previousIds=config.gallery.map(i=>i.id);
      }
      document.documentElement.style.setProperty('--clock-size',config.clockSize);document.documentElement.style.setProperty('--dim',config.dim);
      block.className=`clock-block ${config.position}`;date.classList.toggle('hidden',!config.showDate);
      caption.classList.toggle('left',config.position==='bottom-right');caption.classList.toggle('centered',config.position==='center');
      if(initial){const saved=config.gallery.findIndex(i=>i.id===remembered?.lastId);showImage(saved>=0?saved:config.imageIndex,true);}
      else if(changed)showImage(config.imageIndex,true);
      else{current=config.gallery.findIndex(i=>i.id===previousId);if(current<0)nextImage();else updateCaption(config.gallery[current]);}
      tick();
    }catch(_){}
  }
  function heartbeat(){fetch('/api/heartbeat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({width:innerWidth,height:innerHeight,clockSize:getComputedStyle(clock).fontSize,clock:clock.textContent,image:config?.gallery[current]?.title||'',imageId:config?.gallery[current]?.id||'',queueRemaining:bag.length})}).catch(()=>{});}
  document.getElementById('frame').addEventListener('click',event=>{if(!event.target.closest('a'))nextImage();});
  refresh();tick();setInterval(tick,1000);setInterval(refresh,2500);setTimeout(heartbeat,2000);setInterval(heartbeat,15000);
})();
