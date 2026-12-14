// Ejecuta el visor real con DOM y carga de imagenes simulados, sin tocar el Nest.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('web/display.js','utf8');
const settle=()=>new Promise(resolve=>setImmediate(resolve));
async function screen(config,storage={}){
  const elements={},intervals={};
  const element=id=>elements[id]??=( {textContent:'',style:{setProperty(){}},classList:{add(){},remove(){},toggle(){}},addEventListener(type,fn){this[type]=fn;}} );
  const context={document:{getElementById:element,documentElement:element('root')},Intl,Date,Math,Set,JSON,innerWidth:1024,innerHeight:600,getComputedStyle:()=>({fontSize:'168px'}),localStorage:{getItem:key=>storage[key]??null,setItem:(key,value)=>storage[key]=value},setInterval(fn,ms){intervals[ms]=fn;},setTimeout(){},fetch:async()=>({ok:true,json:async()=>structuredClone(config)}),Image:class{set src(value){Promise.resolve().then(()=>this.onload());}}};
  vm.runInNewContext(source,context);await settle();
  return {current:()=>element('art-title').textContent,next:async()=>{element('frame').click({target:{closest:()=>null}});await settle();},refresh:async()=>{await intervals[2500]();await settle();},storage};
}
(async()=>{
  const config={gallery:Array.from({length:9},(_,i)=>({id:'image-'+i,title:'Image '+i,src:'/assets/'+i+'.jpg',credit:'NASA'})),galleryRevision:'1',imageIndex:2,imageRevision:0,clockSize:168,dim:.14,interval:120,position:'bottom-left',hour24:false,showDate:true,showCredit:true,autoRotate:true,randomOrder:true};
  for(let run=0;run<20;run++){
    const view=await screen(config),first=[view.current()];
    for(let i=1;i<9;i++){await view.next();first.push(view.current());}
    assert.equal(new Set(first).size,9,'La primera tanda repite una imagen');
    const previous=view.current(),second=[];
    for(let i=0;i<9;i++){await view.next();second.push(view.current());}
    assert.notEqual(previous,second[0],'Se repite al cambiar de tanda');
    assert.equal(new Set(second).size,9,'La segunda tanda repite una imagen');
    await view.next();const before=JSON.parse(view.storage['arte-hora-rotation']);
    const resumed=await screen(config,view.storage);
    assert.equal(resumed.current(),view.current(),'No conserva la imagen al volver a abrir');
    assert.deepEqual(JSON.parse(resumed.storage['arte-hora-rotation']).bag,before.bag,'No conserva la tanda pendiente');
  }
  const live=await screen(config);await live.next();const previous=live.current();
  config.gallery.unshift({id:'new-image',title:'A new Earth image',src:'/assets/new.jpg',credit:'NASA'});config.galleryRevision='2';config.imageIndex++;
  await live.refresh();assert.equal(live.current(),previous,'Una novedad interrumpe la imagen actual');
  config.imageIndex=0;config.imageRevision++;
  await live.refresh();assert.equal(live.current(),'A new Earth image','No responde a la seleccion manual');
  console.log(JSON.stringify({shuffle_no_repeats:true,batch_boundary_no_repeat:true,reopen_preserves_rotation:true,live_gallery_preserves_image:true,manual_selection:true,runs:20}));
})().catch(error=>{console.error(error);process.exitCode=1;});
