const $ = s => document.querySelector(s)
const add = (parent,tag,value='') => {
  const node=document.createElement(tag)
  node.textContent=value
  parent.append(node)
  return node
}
let data, selected, serial=0, page
function navigate(name){
  page=name
  $('h1').textContent=name
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.title===name))
  const panels={Overview:'stats traffic system sentinel log', Sentinel:'sentinel log',
                Blackbox:'sentinel blackbox log', System:'system'}
  document.querySelectorAll('section,#stats').forEach(n=>n.hidden=!panels[name].split(' ').includes(n.id))
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>navigate(b.title))
$('#fold').onclick=()=>$('aside').classList.toggle('mini')
navigate('Overview')
const fields=e=>[e.time.replace('T',' '),e.host,e.user,e.source,e.action]
function table(){
  const query=$('[type=search]').value.toLowerCase()
  const rows=data.events.filter(e=>fields(e).join(' ').toLowerCase().includes(query))
  $('#count').textContent=rows.length+' of '+data.events.length+' records'
  $('tbody').replaceChildren()
  rows.reverse().forEach(e=>{
    const row=add($('tbody'),'tr')
    fields(e).forEach(v=>add(row,'td',v))
    if(e.action==='Login failed') row.lastChild.className='warn'
  })
}
$('[type=search]').oninput=()=>{if(data)table()}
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
  Object.entries(metrics).forEach(([k,v])=>{
    add($('#meters'),'div',k+' · '+v+'%')
    const meter=add($('#meters'),'progress')
    meter.max=100; meter.value=v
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
    button.onclick=()=>{$('[type=search]').value=key;table()}
  }
  $('#detail').textContent=bins.size?'Select a minute to filter the log. Clear search to reset.':'No activity recorded.'
  if(!alerts.length)$('#alerts').textContent='No matching sign-ins in this window.'
  $('#trace').textContent='Select Investigate to inspect the evidence.'
  alerts.slice().reverse().forEach(group=>{
    const end=group.at(-1), id=end.time+'-'+end.record
    const row=add($('#alerts'),'div')
    add(row,'em','HIGH · HT-001  ')
    row.append(end.user+' on '+end.host+' · '+(group.length-1)+' failures followed by success · '+end.time+' UTC')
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
  for(const s of ['#stats','#meters','#bars','#detail','#alerts','#trace','tbody','#count'])$(s).replaceChildren()
}
async function refresh(){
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
    if(token===serial)$('#status').textContent='Refresh failed. Displayed data may be stale.'
  }
}
$('select').onchange=()=>{selected=data=null;clearPanels();$('[type=search]').value='';refresh()}
$('#refresh').onclick=refresh
setInterval(()=>{if($('[type=checkbox]').checked)refresh()},15000)
refresh()
