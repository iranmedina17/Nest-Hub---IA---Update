(() => {
  let config,timer,shown=12;
  const ids=['clockSize','dim','interval','position','hour24','showDate','showCredit','autoRotate','autoReturn','randomOrder'];
  async function post(url,data={}){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const value=await r.json();if(!r.ok)throw new Error(value.error||'No se pudo guardar');return value;}
  function labels(){document.getElementById('clockSizeValue').textContent=document.getElementById('clockSize').value+' px';document.getElementById('dimValue').textContent=document.getElementById('dim').value+' %';}
  function values(){const out={};for(const id of ids){const e=document.getElementById(id);out[id]=e.type==='checkbox'?e.checked:e.type==='range'||id==='interval'?Number(e.value):e.value;}out.dim/=100;return out;}
  async function save(extra={}){try{config={...config,...await post('/api/config',{...values(),...extra})};document.getElementById('saved').textContent='Guardado';document.querySelectorAll('.art-card').forEach(e=>e.classList.toggle('selected',Number(e.dataset.index)===config.imageIndex));}catch(error){document.getElementById('saved').textContent=error.message;}}
  function renderGallery(){
    const gallery=document.getElementById('gallery'),filter=document.getElementById('gallery-filter').value;
    const artworks=config.gallery.map((art,i)=>({...art,index:i})).filter(art=>filter==='all'||art.provider===filter);
    gallery.replaceChildren();
    for(const art of artworks.slice(0,shown)){
      const b=document.createElement('button');b.className='art-card'+(art.index===config.imageIndex?' selected':'');b.dataset.index=art.index;b.setAttribute('aria-label',art.title);
      const image=document.createElement('img');image.src=art.src;image.alt=art.title;image.loading='lazy';
      const label=document.createElement('span');label.textContent=art.title;b.append(image,label);b.addEventListener('click',()=>save({imageIndex:art.index}));gallery.append(b);
    }
    document.getElementById('more-gallery').hidden=shown>=artworks.length;
    document.getElementById('gallery-summary').textContent=`${config.gallery.length} imágenes · Paisajes, Tierra y astronomía. Se mezclan antes de repetir.`;
  }
  async function initialize(){const r=await fetch('/api/config');config=await r.json();for(const id of ids){const e=document.getElementById(id);if(e.type==='checkbox')e.checked=config[id];else e.value=id==='dim'?Math.round(config[id]*100):config[id];e.addEventListener('input',()=>{labels();clearTimeout(timer);timer=setTimeout(()=>save(),300);});}labels();renderGallery();}
  function feedsStatus(feeds){
    const container=document.getElementById('feed-sources');container.replaceChildren();
    for(const source of Object.values(feeds.providers)){const item=document.createElement('span');item.className='source-chip'+(source.error?' source-warning':'');item.textContent=`${source.name} · ${source.count}`;item.title=source.error||source.note||'Colección disponible sin conexión';container.append(item);}
    const button=document.getElementById('refresh-gallery');button.disabled=feeds.refreshing;button.textContent=feeds.refreshing?'Buscando novedades…':'Buscar novedades';
    const note=document.createElement('p');note.className='feeds-note';note.textContent=feeds.refreshing?'Actualizando las colecciones sin interrumpir el reloj.':`Actualización cada 12 horas${feeds.lastRefresh?' · Última: '+new Date(feeds.lastRefresh*1000).toLocaleString('es-EC',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):''}. Las imágenes guardadas siguen disponibles sin Internet.`;container.append(note);
  }
  async function status(){try{
    const d=await(await fetch('/api/status')).json();document.getElementById('status-message').textContent=d.cast.message;document.getElementById('status-dot').className='dot '+d.cast.state;document.getElementById('cast').disabled=d.cast.state==='busy';
    if(d.feeds)feedsStatus(d.feeds);
    if(config){const next=await(await fetch('/api/config')).json();if(next.galleryRevision!==config.galleryRevision){config={...config,gallery:next.gallery,galleryRevision:next.galleryRevision,imageIndex:next.imageIndex};renderGallery();}}
  }catch(_){document.getElementById('status-message').textContent='El servicio local no responde';}}
  document.getElementById('cast').addEventListener('click',async()=>{try{await post('/api/cast');status();}catch(e){document.getElementById('status-message').textContent=e.message;}});
  document.getElementById('stop').addEventListener('click',async()=>{try{await post('/api/stop-cast');status();}catch(e){document.getElementById('status-message').textContent=e.message;}});
  document.getElementById('gallery-filter').addEventListener('change',()=>{shown=12;renderGallery();});
  document.getElementById('more-gallery').addEventListener('click',()=>{shown+=12;renderGallery();});
  document.getElementById('refresh-gallery').addEventListener('click',async()=>{try{await post('/api/refresh-gallery');status();}catch(e){document.getElementById('saved').textContent=e.message;}});
  initialize().then(status).catch(e=>document.getElementById('saved').textContent=e.message);setInterval(status,3000);
})();
