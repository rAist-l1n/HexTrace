const $ = s => document.querySelector(s)
const add = (parent,tag,value='') => {
  const node=document.createElement(tag)
  node.textContent=value
  parent.append(node)
  return node
}
let data, selected, serial=0, page
function navigate(name){
  if(page==='Pulse' && name!=='Pulse') stopProcesses()
  page=name
  $('h1').textContent=name
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.title===name))
  const panels={Overview:'stats traffic system sentinel log', Sentinel:'sentinel log',
                Blackbox:'sentinel blackbox log', Pulse:'system pulse'}
  document.querySelectorAll('section,#stats').forEach(n=>n.hidden=!panels[name].split(' ').includes(n.id))
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>navigate(b.title))
$('#fold').onclick=()=>$('aside').classList.toggle('mini')
navigate('Overview')
const fields=e=>[e.time.replace('T',' '),e.host,e.user,e.source,e.action,e.event_id||"-",e.domain||"-",e.logon_type||"-",e.status||"-",e.substatus||"-"]
function table(){
  const query=$('#log input').value.toLowerCase()
  const rows=data.events.filter(e=>fields(e).join(' ').toLowerCase().includes(query))
  $('#count').textContent=rows.length+' of '+data.events.length+' records'
  $('#log tbody').replaceChildren()
  rows.reverse().forEach(e=>{
    const row=add($('#log tbody'),'tr')
    fields(e).forEach(v=>add(row,'td',v))
    if(e.action==='Login failed') row.children[4].className='warn'
  })
}
$('#log input').oninput=()=>{if(data)table()}
function render(){
  const {events,alerts,metrics}=data
  const bins=new Map()
  let failures=0
  for(const e of events){
    const key=e.time.slice(0,16).replace('T',' ')
    if(!bins.has(key))bins.set(key,[0,0])
    const fail=Number(e.action==='Login failed')
    failures+=fail
    bins.get(key)[fail]++
  }
  const stats={Events:events.length,Failures:failures,Hosts:new Set(events.map(e=>e.host)).size,Alerts:alerts.length}
  Object.entries(stats).forEach(([k,v])=>add(add($('#stats'),'article',k),'b',v))
  const {cores,uptime,rates,processes}=data.pulse
  const duration=Math.floor(uptime/86400)+'d '+Math.floor(uptime%86400/3600)+'h '+Math.floor(uptime%3600/60)+'m'
  $('#health').textContent='SQLite connected   /   '+$('select').selectedOptions[0].text+
    (data.warning?' · CACHED':'')+'   /   Uptime '+duration+'   /   '+data.excluded+' excluded from HT-001'
  function meter(parent,label,v){
    const box=add(parent,'div')
    add(box,'span',label)
    add(box,'strong',v+'%')
    const track=add(box,'div')
    track.className='track'
    track.setAttribute('aria-label',label+' '+v+'%')
    add(track,'div').style.width=v+'%'
  }
  cores.forEach((v,i)=>meter($('#cores'),'CPU '+String(i).padStart(2,'0'),v))
  const counts={Processes:processes,Uptime:duration,Receive:rates?rates[0]+' KiB/s':'Sampling…',Send:rates?rates[1]+' KiB/s':'Sampling…'}
  Object.entries(counts).forEach(([k,v])=>add(add($('#counters'),'article',k),'b',v))
  Object.entries(metrics).forEach(([k,v])=>{
    meter($('#meters'),k,v)
  })
  const peak=Math.max(1,...Array.from(bins.values(),a=>a[0]+a[1]))
  for(const [key,[ok,bad]] of bins){
    const button=add($('#bars'),'button')
    const bar=add(button,'i')
    bar.style.height=(ok+bad)*90/peak+'px'
    bar.style.setProperty('--split',100*bad/(ok+bad)+'%')
    button.append(key.slice(-5))
    button.title=key+' UTC · '+ok+' succeeded · '+bad+' failed'
    button.onfocus=button.onmouseenter=()=>$('#detail').textContent=button.title
    button.onclick=()=>{$('#log input').value=key;table()}
  }
  $('#detail').textContent=bins.size?'Select a minute to filter the log. Clear search to reset.':'No activity recorded.'
  if(!alerts.length)$('#alerts').textContent='No matching sign-ins in this window.'
  $('#trace').textContent='Select Investigate to inspect the evidence.'
  alerts.slice().reverse().forEach(group=>{
    const end=group.at(-1), id=end.time+'-'+end.record
    const row=add($('#alerts'),'div')
    row.className='incident'
    add(row,'em','HIGH · HT-001 ')
    row.append(end.user+(end.source==='-'?' (local context, IP unavailable)':'')+' on '+end.host+' · '+(group.length-1)+' failures followed by success · '+end.time+' UTC')
    add(row,'button','Investigate').onclick=()=>{
      selected=id; navigate('Blackbox'); trace(); $('#blackbox').scrollIntoView()
    }
    function trace(){
      $('#trace').replaceChildren()
      group.forEach(e=>add($('#trace'),'p',fields(e).join(' · ')))
    }
    if(selected===id)trace()
  })
  table()
}
function clearPanels(){
  for(const s of ['#cores','#counters','#health','#stats','#meters','#bars','#detail','#alerts','#trace','#log tbody','#count'])$(s).replaceChildren()
}
async function refresh(){
  loadProcesses()
  const token=++serial
  $('#status').textContent='Refreshing…'
  try{
    const response=await fetch('/api/'+$('select').value,{method:'POST',headers:{'X-HexTrace':'local'}})
    const result=await response.json()
    if(token!==serial)return
    data=result;clearPanels();render()
    $('#status').className=data.warning?'warn':''
    $('#status').textContent=data.warning||'Updated '+new Date().toLocaleTimeString()+' · Latest 1,000 events maximum'
  }catch{
    if(token===serial){$('#status').textContent='Refresh failed. Displayed data may be stale.';$('#health').textContent='Connection unavailable'}
  }
}
$('select').onchange=()=>{selected=data=null;clearPanels();$('#log input').value='';refresh()}
$('#refresh').onclick=refresh
setInterval(()=>{if($('[type=checkbox]').checked)refresh()},15000)

const columns={name:'Process',pid:'PID',ppid:'Parent PID',owner:'Owner',cpu:'CPU %',memory:'RAM MiB',age:'Elapsed'}
let processes=[], sortKey='memory', direction=-1, enabled=false, request=null
for(const [key,label] of Object.entries(columns)){
  const th=add($('#columns'),'th')
  add(th,'button',label).onclick=()=>{
    direction=sortKey===key?-direction:1
    sortKey=key
    drawProcesses()
  }
}
function drawProcesses(){
  const query=$('#filter').value.trim().toLowerCase()
  const rows=processes.filter(p=>[p.name,p.owner,p.pid,p.ppid].join(' ').toLowerCase().includes(query))
  rows.sort((a,b)=>{
    const x=a[sortKey], y=b[sortKey]
    if(x==null || y==null)return Number(x==null)-Number(y==null)
    return direction*(typeof x==='string'?x.localeCompare(y):x-y) || a.pid-b.pid
  })
  Object.keys(columns).forEach((key,i)=>{
    $('#columns').children[i].setAttribute('aria-sort',key!==sortKey?'none':direction===1?'ascending':'descending')
  })
  $('#notice').textContent=rows.length+' of '+processes.length+' processes'
  const body=$('#rows')
  body.replaceChildren()
  for(const p of rows){
    const row=add(body,'tr')
    const seconds=p.age
    const elapsed=Math.floor(seconds/3600)+'h '+Math.floor(seconds%3600/60)+'m '+seconds%60+'s'
    for(const v of [p.name,p.pid,p.ppid,p.owner,p.pending?'Sampling…':p.cpu,
                    p.memory==null?null:(p.memory/1048576).toFixed(1),seconds==null?null:elapsed]){
      add(row,'td',v??'–')
    }
  }
}
function stopProcesses(){
  enabled=false
  request?.abort()
  request=null
  processes=[]
  $('#rows').replaceChildren()
  $('#filter').value=''
  $('#filter').disabled=true
  $('#processList').hidden=true
  $('#monitor').textContent='Show processes'
  $('#monitor').setAttribute('aria-pressed','false')
  $('#notice').textContent='Process details are off.'
}
async function loadProcesses(){
  if(!enabled || page!=='Pulse' || document.hidden || request)return
  const controller=new AbortController()
  request=controller
  try{
    const response=await fetch('/api/processes',{method:'POST',headers:{'X-HexTrace':'local'},signal:controller.signal})
    if(!response.ok)throw Error()
    const result=await response.json()
    if(controller.signal.aborted)return
    processes=result.rows
    drawProcesses()
    $('#filter').disabled=false
  }catch{
    if(!controller.signal.aborted){
      processes=[]
      $('#rows').replaceChildren()
      $('#filter').disabled=true
      $('#notice').textContent='Process read failed. Try Refresh.'
    }
  }finally{
    if(request===controller)request=null
  }
}
$('#filter').oninput=drawProcesses
$('#monitor').onclick=()=>{
  if(enabled)return stopProcesses()
  enabled=true
  $('#monitor').textContent='Hide processes'
  $('#monitor').setAttribute('aria-pressed','true')
  $('#processList').hidden=false
  $('#notice').textContent='Reading processes…'
  loadProcesses()
}
stopProcesses()
refresh()
