import {useEffect,useRef,useState} from 'react';
import {toBlob} from 'html-to-image';
import {Search,Upload,RefreshCw,Download,Copy,ChevronLeft,ChevronRight,AlertCircle,CheckCircle2,FileSpreadsheet,ArrowUpRight,Sun,Moon} from 'lucide-react';

const API=(import.meta as any).env.VITE_API_URL||'http://localhost:8000';
const cols=[['market','Market'],['dm','DM'],['store_name','Store Name'],['item','Item'],['item_desc','Item Description'],['serial','Serial'],['age','Age']];
const NAV:[string,string][]=[['Dashboard','Dashboard'],['Device Search','Device search'],['Detailed RMA Report','Detailed report'],['Administration','Admin']];
type Row=Record<string,any>;
type Theme='light'|'dark';
async function request(path:string,init?:RequestInit){const r=await fetch(API+path,init);const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.detail||'Request failed');return j;}
const fmt=(n:any)=>typeof n==='number'?n.toLocaleString():'—';
const ageClass=(a:number)=>a>30?'a2':a>10?'a1':'a0';

function App(){
 const [page,setPage]=useState('Dashboard'),[status,setStatus]=useState<any>(null),[dash,setDash]=useState<any>(null),[error,setError]=useState('');
 const [theme,setTheme]=useState<Theme>(()=>{try{return (localStorage.getItem('rma-theme') as Theme)||'light';}catch{return 'light';}});
 const [serial,setSerial]=useState(''),[device,setDevice]=useState<Row|null>(null),[deviceMsg,setDeviceMsg]=useState('');
 const [filters,setFilters]=useState({market:'',dm:'',store:'',serial:'',age_buckets:[] as string[]}),[report,setReport]=useState<any>({results:[],total:0,page:1,pages:0,filters:{markets:[],dms:[],stores:[]}}),[pageNo,setPageNo]=useState(1);
 const [adminToken,setAdminToken]=useState(sessionStorage.getItem('adminToken')||''),[file,setFile]=useState<File|null>(null),[pending,setPending]=useState<any>(null),[uploadMsg,setUploadMsg]=useState('');
 const [busy,setBusy]=useState(false),[copied,setCopied]=useState(false),[ageOpen,setAgeOpen]=useState(false);
 const reportBoxRef=useRef<HTMLDivElement|null>(null),ageRef=useRef<HTMLDetailsElement|null>(null);
 const qs=(obj:any)=>Object.entries(obj).filter(([_k,v])=>v!==''&&v!==null&&v!==undefined&&!(Array.isArray(v)&&v.length===0)).map(([k,v])=>`${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join('&');

 useEffect(()=>{const h=(e:MouseEvent)=>{const d=ageRef.current;if(d?.open&&!d.contains(e.target as Node))d.open=false;};document.addEventListener('pointerdown',h);return()=>document.removeEventListener('pointerdown',h);},[]);
 useEffect(()=>{document.documentElement.dataset.theme=theme;try{localStorage.setItem('rma-theme',theme);}catch{}},[theme]);
 async function refresh(){try{const s=await request('/api/admin/status');setStatus(s);if(s.published){setDash(await request('/api/dashboard'));}else setDash(null);setError('');}catch(e:any){setError(e.message);}}
 useEffect(()=>{refresh();},[]);
 async function loadReport(p=1){setBusy(true);try{const data=await request('/api/rma/details?'+qs({...filters,store:filters.store,page:p,page_size:25}));setReport(data);setPageNo(p);}catch(e:any){setError(e.message);}finally{setBusy(false);}}
 useEffect(()=>{if(page==='Detailed RMA Report'&&status?.published)loadReport(1);},[page,filters,status?.published]);
 useEffect(()=>{if(page!=='Detailed RMA Report')return;setFilters(current=>{const next={...current};let changed=false;for(const [key,list] of [['market',report.filters?.markets],['dm',report.filters?.dms],['store',report.filters?.stores]] as const){if(next[key]&&next[key]!=='Unassigned DM'&&Array.isArray(list)&&list.length>0&&!list.includes(next[key])){next[key]='';changed=true;}}return changed?next:current;});},[report.filters,page]);
 function openReport(f:Partial<typeof filters>){setReport((r:any)=>({...r,filters:{markets:[],dms:[],stores:[]}}));setFilters({market:'',dm:'',store:'',serial:'',age_buckets:[],...f});setPageNo(1);setError('');setPage('Detailed RMA Report');window.scrollTo({top:0});}
 async function searchDevice(){setBusy(true);setDevice(null);setDeviceMsg('');try{const d=await request('/api/devices/search?serial='+encodeURIComponent(serial));setDevice(d.results[0]||null);setDeviceMsg(d.count?'':'No matching serial number found.');}catch(e:any){setDeviceMsg(e.message);}finally{setBusy(false);}}
 async function upload(){if(!file||!adminToken){setUploadMsg('Choose a workbook and enter the administrator token.');return;}setBusy(true);try{const fd=new FormData();fd.append('file',file);const d=await request('/api/admin/upload',{method:'POST',headers:{'X-Admin-Token':adminToken},body:fd});setPending(d.report);setUploadMsg('Validation successful. Review the summary and publish.');sessionStorage.setItem('adminToken',adminToken);}catch(e:any){setUploadMsg(e.message);}finally{setBusy(false);}}
 async function publish(){setBusy(true);try{const d=await request('/api/admin/publish',{method:'POST',headers:{'X-Admin-Token':adminToken}});setUploadMsg(d.message);setPending(null);await refresh();}catch(e:any){setUploadMsg(e.message);}finally{setBusy(false);}}
 async function exportExcel(mode='filtered'){try{const r=await fetch(API+'/api/rma/export?'+qs({...filters,mode}));if(!r.ok)throw new Error('Export failed');const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`rma_${mode}_report.xlsx`;a.click();URL.revokeObjectURL(url);}catch(e:any){setError(e.message);}}
 async function makeSnapshot():Promise<Blob>{
  const box=reportBoxRef.current;
  if(!box) throw new Error('Report is not ready yet.');
  const clone=box.cloneNode(true) as HTMLElement;
  clone.classList.add('snap');
  const stage=document.createElement('div');
  stage.style.cssText='position:fixed;left:-10000px;top:0;width:max-content;pointer-events:none';
  stage.appendChild(clone);document.body.appendChild(stage);
  try{
   if((document as any).fonts?.ready) await (document as any).fonts.ready;
   await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(null))));
   const bg=getComputedStyle(document.documentElement).getPropertyValue('--snap').trim()||'#F3EFE6';
   const opts={pixelRatio:2,backgroundColor:bg,cacheBust:true};
   const ua=navigator.userAgent;
   if(/iPhone|iPad|iPod/.test(ua)||(/Safari/.test(ua)&&!/Chrome|Chromium|Android/.test(ua))) await toBlob(clone,opts);
   const blob=await toBlob(clone,opts);
   if(!blob) throw new Error('Could not create the report image.');
   return blob;
  }finally{stage.remove();}
 }
 async function copyRows(){
  try{
   if(!navigator.clipboard?.write||typeof ClipboardItem==='undefined') throw new Error('Copying images is not supported in this browser. Use Save image instead.');
   await navigator.clipboard.write([new ClipboardItem({'image/png':makeSnapshot()})]);
   setError('');setCopied(true);setTimeout(()=>setCopied(false),2500);
  }catch(e:any){setError((e?.message||'Could not copy the report image.')+' You can use Save image instead.');}
 }
 async function saveImage(){
  try{
   const blob=await makeSnapshot();const url=URL.createObjectURL(blob);
   const a=document.createElement('a');a.href=url;a.download='rma_report.png';document.body.appendChild(a);a.click();a.remove();
   setTimeout(()=>URL.revokeObjectURL(url),5000);setError('');
  }catch(e:any){setError(e?.message||'Could not save the report image.');}
 }

 const ready=status?.published;
 const pend=dash?.blank_rma??0,mid=dash?.blank_rma_10_30??0,over=dash?.blank_rma_over_30??0;
 const low=dash?.blank_rma_0_10??Math.max(0,pend-mid-over);
 const seg=Math.max(1,low+mid+over);
 const dms:any[]=dash?.dm_10_30||[];
 const dmMax=Math.max(1,...dms.map(d=>d.devices));
 const sel=(v:string)=>v?'s':'';
 const anyFilter=!!(filters.market||filters.dm||filters.store||filters.serial||filters.age_buckets.length);

 return <div className="shell"><div className="wrap">
  <header className="bar gl">
   <button className="logo" onClick={()=>setPage('Dashboard')}>RMA Dashboard</button>
   <nav className="nav" aria-label="Main">{NAV.map(([key,label])=><button key={key} className={page===key?'on':''} aria-current={page===key?'page':undefined} onClick={()=>setPage(key)}>{label}</button>)}</nav>
   <div className="barright"><span className={`live ${ready?'':'off'}`}>{ready?'Data live':'Awaiting upload'}</span>
    <button className="themebtn" onClick={()=>setTheme(theme==='light'?'dark':'light')} aria-label={theme==='light'?'Switch to dark mode':'Switch to light mode'} title={theme==='light'?'Dark mode':'Light mode'}>{theme==='light'?<Moon size={18}/>:<Sun size={18}/>}</button></div>
  </header>
  <div className="content">
  {error&&<div className="alert error gl" role="alert"><AlertCircle size={17}/>{error}<button onClick={()=>setError('')}>Dismiss</button></div>}
  {!ready&&page!=='Administration'&&<div className="empty-state gl"><FileSpreadsheet size={30}/><h2>No report published yet</h2><p>An administrator needs to upload, validate and publish an RMA workbook before client reports become available.</p><button className="btn o" onClick={()=>setPage('Administration')}>Go to administration <ArrowUpRight size={16}/></button></div>}

  {page==='Dashboard'&&ready&&<>
   <section className="hero">
    <div className="rv">
     <div className="eb">RMA pending · aged 10–30 days</div>
     <h1 className="big">{fmt(dash?.blank_rma_10_30)}</h1>
     <p className="cap">Devices with a blank RMA that are past the 10-day mark and still under 30. This is the number to bring down.</p>
    </div>
    <div className="rv gl agepanel" style={{animationDelay:'.15s'}}>
     <div className="eb" style={{color:'var(--mute)'}}>Age of every pending device</div>
     <div className="strip" role="img" aria-label={`${low} devices 0–10 days, ${mid} devices 10–30 days, ${over} devices over 30 days`}><div style={{width:`${low/seg*100}%`,background:'var(--seg-lo)'}}/><div className="hz" style={{width:`${mid/seg*100}%`}}/><div style={{width:`${over/seg*100}%`,background:'var(--seg-hi)'}}/></div>
     <div className="lg"><div><small>0–10 days</small><b>{fmt(low)}</b></div><div><small style={{color:'var(--acc-text)'}}>10–30 days</small><b style={{color:'var(--acc)'}}>{fmt(mid)}</b></div><div><small>Over 30 days</small><b>{fmt(over)}</b></div></div>
     <div className="tot"><div><small>Total devices</small><b>{fmt(dash?.total_devices)}</b></div><div><small>RMA pending</small><b>{fmt(dash?.blank_rma)}</b></div></div>
    </div>
   </section>
   <section className="rv" style={{animationDelay:'.3s'}}>
    <div className="sec"><h2>Pending by district manager</h2><span>10–30 days · {fmt(mid)} devices · select a manager to open their devices</span><div className="secbtns"><button className="btn" onClick={refresh}><RefreshCw size={15}/> Refresh</button><button className="btn o" onClick={()=>openReport({age_buckets:['10-30']})}>See detailed report <ArrowUpRight size={15}/></button></div></div>
    <div className="gl glt"><div className="tablewrap"><table>
     <thead><tr><th scope="col" className="hide-s" style={{width:'8%'}}>#</th><th scope="col" style={{width:'30%'}}>District manager</th><th scope="col" style={{width:'50%'}}>Share of {fmt(mid)}</th><th scope="col" style={{width:'12%',textAlign:'right'}}>Devices</th></tr></thead>
     <tbody>{dms.length?dms.map((x,i)=><tr key={x.dm} className="dmrow" onClick={()=>openReport({dm:x.dm,age_buckets:['10-30']})}><td className="hide-s"><span className="rk">{String(i+1).padStart(2,'0')}</span></td><td><button className="rowlink" aria-label={`Open ${x.dm} in the detailed report, ${x.devices} pending devices`}>{x.dm}<ArrowUpRight size={14}/></button></td><td><div className="mb" style={{width:`${x.devices/dmMax*100}%`}}/></td><td><div className="n">{x.devices}</div></td></tr>):<tr><td colSpan={4} className="noresults">No RMA pending devices in this age range.</td></tr>}</tbody>
    </table></div></div>
    <div className="foot">Last published: {dash?.report?.processed_at||'—'} · Source: {dash?.report?.filename||'—'}</div>
   </section></>}

  {page==='Device Search'&&ready&&<>
   <section className="head rv"><div><div className="eb">Device lookup</div><h1>Find a device</h1><p>Search the active report using an exact serial number.</p></div></section>
   <section className="panel searchpanel gl"><label htmlFor="serial">Serial number</label><div className="searchbar"><input id="serial" value={serial} onChange={e=>setSerial(e.target.value)} onKeyDown={e=>e.key==='Enter'&&searchDevice()} placeholder="Enter device serial number"/><button className="btn o" disabled={!serial.trim()||busy} onClick={searchDevice}><Search size={16}/> Search</button></div>{deviceMsg&&<p className="muted">{deviceMsg}</p>}</section>
   {device&&<section className="panel gl"><div className="panelhead"><div><h2>Device details</h2><p>Matching record from the active RMA report.</p></div><span className={device.rma?'tag good':'tag warn'}>{device.rma?'RMA assigned':'RMA missing'}</span></div><div className="detailgrid">{[['Market',device.market],['DM',device.dm],['Store Name',device.store_name],['Item',device.item],['Item Description',device.item_desc],['Serial',device.serial],['RMA',device.rma||'Missing'],['Age',`${device.age} days`]].map(([k,v])=><div className="detail" key={k}><small>{k}</small><b className={k==='RMA'&&!device.rma?'missing-rma':''}>{v||'—'}</b></div>)}</div></section>}</>}

  {page==='Detailed RMA Report'&&ready&&<>
   <section className="head rv"><div><div className="eb">Device-level report</div><h1>Detailed RMA</h1></div><button className="btn o" onClick={()=>exportExcel('filtered')}><Download size={16}/> Export filtered</button></section>
   <section className="rv" style={{animationDelay:'.15s'}}>
    <div className="fl">
     <label className={`f gl ${sel(filters.market)}`}><span>Market</span><select value={filters.market} onChange={e=>setFilters({...filters,market:e.target.value})}><option value="">All markets</option>{report.filters?.markets?.map((x:string)=><option key={x}>{x}</option>)}</select></label>
     <label className={`f gl ${sel(filters.dm)}`}><span>District manager</span><select value={filters.dm} onChange={e=>setFilters({...filters,dm:e.target.value})}><option value="">All DMs</option>{filters.dm&&!report.filters?.dms?.includes(filters.dm)&&<option>{filters.dm}</option>}{report.filters?.dms?.map((x:string)=><option key={x}>{x}</option>)}</select></label>
     <label className={`f gl ${sel(filters.store)}`}><span>Store</span><select value={filters.store} onChange={e=>setFilters({...filters,store:e.target.value})}><option value="">All stores</option>{report.filters?.stores?.map((x:string)=><option key={x}>{x}</option>)}</select></label>
     <div className={`f gl ${filters.age_buckets.length?'s':''} ${ageOpen?'up':''}`}><span>Age range</span><details ref={ageRef} onToggle={e=>setAgeOpen((e.currentTarget as HTMLDetailsElement).open)}><summary>{filters.age_buckets.length?`${filters.age_buckets.length} range${filters.age_buckets.length>1?'s':''} selected`:'All age ranges'}<span aria-hidden>▾</span></summary><div className="age-menu">{[['0-10','0–10 days'],['10-30','10–30 days'],['30+','Over 30 days']].map(([value,label])=><label className="age-option" key={value}><input type="checkbox" checked={filters.age_buckets.includes(value)} onChange={e=>setFilters({...filters,age_buckets:e.target.checked?[...filters.age_buckets,value]:filters.age_buckets.filter(x=>x!==value)})}/><span>{label}</span></label>)}<button type="button" className="age-clear" onClick={()=>setFilters({...filters,age_buckets:[]})}>Clear selection</button></div></details></div>
     <label className={`f gl grow ${sel(filters.serial)}`}><span>Serial search</span><input value={filters.serial} onChange={e=>setFilters({...filters,serial:e.target.value})} placeholder="Type a serial…"/></label>
     {anyFilter&&<button className="btn" onClick={()=>setFilters({market:'',dm:'',store:'',serial:'',age_buckets:[]})}>Reset</button>}
    </div>
    <div className="cnt"><div><b>{fmt(report.total||0)}</b> <span>&nbsp;matching devices</span></div><div className="secbtns"><button className="btn" onClick={copyRows}><Copy size={15}/> {copied?'Copied':'Copy as image'}</button><button className="btn" onClick={saveImage}><Download size={15}/> Save image</button></div></div>
    <div className="gl glt"><div className="snapshot-report" ref={reportBoxRef}><div className="tablewrap"><table className="rtable">
     <thead><tr>{cols.map(([k,v])=><th scope="col" key={k}>{v}</th>)}</tr></thead>
     <tbody>{report.results?.map((r:Row,i:number)=><tr key={r.serial+i}><td data-label="Market">{r.market}</td><td data-label="DM">{r.dm}</td><td data-label="Store">{r.store_name}</td><td data-label="Item">{r.item}</td><td className="desc" data-label="Description">{r.item_desc}</td><td data-label="Serial"><span className="sn">{r.serial}</span></td><td data-label="Age"><span className={`ch ${ageClass(r.age)}`}>{r.age} d</span></td></tr>)}</tbody>
    </table>{!report.results?.length&&<div className="noresults">No records match the selected filters.</div>}</div></div></div>
    <div className="pagination"><span>Page {report.page||1} of {Math.max(1,report.pages||1)}</span><div><button className="btn ico" aria-label="Previous page" disabled={pageNo<=1} onClick={()=>loadReport(pageNo-1)}><ChevronLeft size={16}/></button><button className="btn ico" aria-label="Next page" disabled={pageNo>=(report.pages||1)} onClick={()=>loadReport(pageNo+1)}><ChevronRight size={16}/></button></div></div>
   </section></>}

  {page==='Administration'&&<>
   <section className="head rv"><div><div className="eb">Data management</div><h1>Administration</h1><p>Upload, validate and publish the latest RMA workbook.</p></div></section>
   <section className="panel adminpanel gl"><div className="panelhead"><div><h2>Upload report</h2><p>Accepted formats: .xls and .xlsx · Maximum 25 MB by default.</p></div><span className="tag neutral">Admin only</span></div>
    <label htmlFor="tok">Administrator token</label><input id="tok" type="password" value={adminToken} onChange={e=>setAdminToken(e.target.value)} placeholder="Enter ADMIN_TOKEN configured on backend"/>
    <label className="uploadbox"><Upload size={25}/><b>{file?.name||'Choose an Excel workbook'}</b><span>Drop a file here or browse your computer</span><input type="file" accept=".xls,.xlsx" onChange={e=>setFile(e.target.files?.[0]||null)}/></label>
    <button className="btn o" disabled={!file||busy} onClick={upload}>{busy?'Validating...':'Upload and validate'}</button>
    {uploadMsg&&<div className="alert gl"><CheckCircle2 size={17}/>{uploadMsg}</div>}
    {pending&&<><div className="summarygrid">{[['Worksheet',pending.sheet],['Total records',pending.total_records],['Blank RMA',pending.blank_rma],['Blank RMA · 10–30 days',pending.blank_rma_10_30],['Duplicate serials',pending.duplicate_serials],['Invalid age records',pending.invalid_age_records]].map(([k,v])=><div className="summaryitem" key={k}><small>{k}</small><b>{v}</b></div>)}</div>
    <h3>Preview · first 10 records</h3><div className="tablewrap"><table><thead><tr>{cols.map(([k,v])=><th scope="col" key={k}>{v}</th>)}</tr></thead><tbody>{pending.preview?.map((r:Row,i:number)=><tr key={i}>{cols.map(([k])=><td key={k}>{r[k]??''}</td>)}</tr>)}</tbody></table></div>
    <button className="btn o publish" onClick={publish} disabled={busy}>Publish report</button></>}
   </section></>}
  </div></div></div>
}
export default App;
