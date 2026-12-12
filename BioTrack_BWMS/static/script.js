const STORE='biotrackProStateV2';
const defaultState={
 role:'',theme:'light',compact:false,
 waste:[
  {id:'W-1001',department:'Laboratory',category:'Red',quantity:12,date:'2026-09-26',time:'09:20',bin:'B-104',status:'Collected',notes:''},
  {id:'W-1002',department:'Ward A',category:'Yellow',quantity:18,date:'2026-09-26',time:'10:10',bin:'B-101',status:'Pending',notes:''},
  {id:'W-1003',department:'ICU',category:'Yellow',quantity:24,date:'2026-09-26',time:'08:40',bin:'B-105',status:'Pending',notes:''},
  {id:'W-1004',department:'Ward B',category:'Blue',quantity:20,date:'2026-09-26',time:'08:10',bin:'B-102',status:'Collected',notes:''},
  {id:'W-1005',department:'Operation Theatre',category:'White',quantity:6,date:'2026-09-26',time:'07:50',bin:'B-103',status:'Collected',notes:''}
 ],
 bins:[
  {id:'B-101',department:'Ward A',category:'Yellow',fill:22,status:'Empty'},
  {id:'B-102',department:'Ward B',category:'Blue',fill:56,status:'Half'},
  {id:'B-103',department:'Operation Theatre',category:'White',fill:61,status:'Half'},
  {id:'B-104',department:'Laboratory',category:'Red',fill:96,status:'Full'},
  {id:'B-105',department:'ICU',category:'Yellow',fill:84,status:'High'},
  {id:'B-106',department:'Emergency',category:'Red',fill:42,status:'Half'}
 ],
 requests:[
  {id:'REQ-001',department:'Laboratory',bin:'B-104',priority:'Urgent',date:'2026-09-26',status:'Pending'},
  {id:'REQ-002',department:'ICU',bin:'B-105',priority:'High',date:'2026-09-26',status:'Assigned'},
  {id:'REQ-003',department:'Ward A',bin:'B-101',priority:'Normal',date:'2026-09-26',status:'Pending'},
  {id:'REQ-004',department:'Ward B',bin:'B-102',priority:'Normal',date:'2026-09-25',status:'Collected'}
 ],
 tasks:[
  {id:'TSK-101',title:'Collect B-104',department:'Laboratory',priority:'Urgent',assignee:'Collection Team',status:'Open'},
  {id:'TSK-102',title:'Pickup ICU route',department:'ICU',priority:'High',assignee:'Sanitation Team',status:'In progress'},
  {id:'TSK-103',title:'Inspect B-102',department:'Ward B',priority:'Normal',assignee:'Collection Team',status:'Open'},
  {id:'TSK-104',title:'Close OT collection',department:'Operation Theatre',priority:'Normal',assignee:'Sanitation Team',status:'Completed'}
 ],
 users:[
  {name:'System Admin',role:'Supervisor',status:'Active',last:'Just now'},
  {name:'Ward Operator',role:'Hospital Staff',status:'Active',last:'5 min ago'},
  {name:'Collection Team',role:'Sanitation Staff',status:'Active',last:'12 min ago'}
 ],
 audit:[{time:'10:30 AM',user:'System Admin',action:'Dashboard opened',module:'Dashboard',ref:'—'},{time:'10:10 AM',user:'Ward Operator',action:'Waste entry created',module:'Waste',ref:'W-1002'},{time:'09:50 AM',user:'Collection Team',action:'Request assigned',module:'Requests',ref:'REQ-002'}]
};
let state=loadState();
const API_BASE = '/api';
let serverReady = false;
const $=id=>document.getElementById(id);
const today=()=>new Date().toISOString().slice(0,10);
const nowTime=()=>new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
function clone(v){return JSON.parse(JSON.stringify(v))}
function loadState(){try{return {...clone(defaultState),...JSON.parse(localStorage.getItem(STORE)||'{}')}}catch{return clone(defaultState)}}
function saveState(){
  localStorage.setItem(STORE,JSON.stringify(state));
  if(serverReady){
    fetch(`${API_BASE}/sync`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)}).then(r=>r.json()).then(x=>{if(x.state)state={...state,...x.state}}).catch(()=>showToast('Saved locally; server sync unavailable'));
  }
}
async function hydrateFromServer(){
  try{const r=await fetch(`${API_BASE}/state`);if(!r.ok)throw new Error('API unavailable');const remote=await r.json();state={...state,...remote};serverReady=true;localStorage.setItem(STORE,JSON.stringify(state));return true}catch(e){serverReady=false;return false}
}
async function apiLogin(){
  const r=await fetch(`${API_BASE}/login`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:$('username').value,password:$('password').value,role:$('role').value})});
  const data=await r.json(); if(!r.ok) throw new Error(data.error||'Login failed'); return data;
}
function roleName(r){return {supervisor:'Supervisor',hospital:'Hospital Staff',sanitation:'Sanitation Staff'}[r]||'Supervisor'}
function addAudit(action,module,ref='—'){state.audit.unshift({time:nowTime(),user:state.role==='supervisor'?'System Admin':roleName(state.role),action,module,ref});state.audit=state.audit.slice(0,50);saveState()}
function showToast(message){const t=$('toast');t.textContent=message;t.classList.add('show');clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>t.classList.remove('show'),2300)}
function showPage(name){document.querySelectorAll('.page').forEach(p=>p.classList.add('hidden'));const page=$('page-'+name);if(!page)return;page.classList.remove('hidden');document.querySelectorAll('.nav-btn').forEach(b=>b.classList.toggle('active',b.dataset.page===name));if(window.innerWidth<851)$('sidebar').classList.remove('open');renderPage(name);}
function renderPage(name){if(name==='dashboard')renderDashboard();if(name==='waste')renderWaste();if(name==='bins')renderBins();if(name==='requests')renderRequests();if(name==='tasks')renderTasks();if(name==='reports')renderReports();if(name==='users')renderUsers();if(name==='audit')renderAudit()}
function applyRolePermissions(){document.querySelectorAll('.supervisor-only').forEach(x=>x.classList.toggle('hidden',state.role!=='supervisor'));document.querySelectorAll('.supervisor-only-page').forEach(x=>x.classList.toggle('hidden',state.role!=='supervisor'));$('currentRole').textContent=roleName(state.role);$('userGreeting').textContent=state.userName|| (state.role==='hospital'?'Team member':state.role==='sanitation'?'Operator':'Admin')}
async function login(){
  try{const data=await apiLogin();state.role=data.user.role;state.userName=data.user.name;saveState();$('loginScreen').classList.add('hidden');$('app').classList.remove('hidden');applyTheme();applyRolePermissions();addAudit('Signed in','Authentication');showPage('dashboard');showToast('Welcome to BioTrack Pro')}
  catch(e){showToast(e.message);$('password').focus()}
}
$('loginForm').addEventListener('submit',e=>{e.preventDefault();login()});
$('logoutBtn').addEventListener('click',()=>{addAudit('Signed out','Authentication');state.role='';saveState();$('app').classList.add('hidden');$('loginScreen').classList.remove('hidden');$('password').value='';showToast('Logged out')});
document.querySelectorAll('.nav-btn').forEach(b=>b.addEventListener('click',()=>showPage(b.dataset.page)));
$('mobileMenuBtn').addEventListener('click',()=>$('sidebar').classList.toggle('open'));
$('themeBtn').addEventListener('click',()=>{state.theme=state.theme==='dark'?'light':'dark';saveState();applyTheme()});
function applyTheme(){document.body.classList.toggle('dark',state.theme==='dark');document.body.classList.toggle('compact',!!state.compact);if($('darkModeToggle'))$('darkModeToggle').checked=state.theme==='dark';if($('compactToggle'))$('compactToggle').checked=!!state.compact}
$('darkModeToggle').addEventListener('change',e=>{state.theme=e.target.checked?'dark':'light';saveState();applyTheme()});$('compactToggle').addEventListener('change',e=>{state.compact=e.target.checked;saveState();applyTheme()});
$('wasteForm').addEventListener('submit',e=>{e.preventDefault();const item={id:'W-'+String(Date.now()).slice(-6),department:$('department').value,category:$('wasteCategory').value,quantity:Number($('quantity').value),date:$('wasteDate').value,time:$('wasteTime').value,bin:$('wasteBin').value,status:'Pending',notes:$('wasteNotes').value};state.waste.unshift(item);const bin=state.bins.find(b=>b.id===item.bin);if(bin)bin.fill=Math.min(100,bin.fill+Math.round(item.quantity/2));addAudit('Waste entry created','Waste',item.id);saveState();e.target.reset();setDefaults();renderWaste();updateHeaderMetrics();showToast('Waste entry saved successfully')});
function setDefaults(){$('wasteDate').value=today();$('wasteTime').value=new Date().toTimeString().slice(0,5);$('requestDate').value=today()}
function renderWaste(){const q=($('wasteSearch')?.value||'').toLowerCase();const f=$('wasteFilter')?.value||'all';const list=state.waste.filter(w=>(f==='all'||w.category===f)&&(`${w.department} ${w.category} ${w.id}`.toLowerCase().includes(q)));$('wasteTable').innerHTML=list.map(w=>`<tr><td><strong>${w.id}</strong></td><td>${w.department}</td><td><span class="category ${w.category.toLowerCase()}">${w.category}</span></td><td>${w.quantity.toFixed(1)} kg</td><td>${w.date}</td><td>${w.bin}</td><td><span class="badge ${w.status==='Collected'?'success':'warning'}">${w.status}</span></td></tr>`).join('')||emptyRow(7,'No matching waste entries');}
$('wasteSearch').addEventListener('input',renderWaste);$('wasteFilter').addEventListener('change',renderWaste);
function renderBins(){const q=($('binSearch').value||'').toLowerCase();$('binGrid').innerHTML=state.bins.filter(b=>`${b.id} ${b.department} ${b.category}`.toLowerCase().includes(q)).map(b=>`<article class="bin-card"><div class="bin-top"><span class="bin-code">${b.id}</span><span class="badge ${b.fill>=85?'danger':b.fill>=50?'warning':'success'}">${b.status}</span></div><h3>${b.department}</h3><p>${b.category} category · ${b.fill}% full</p><div class="fill-track"><i class="${b.fill>=85?'fill-high':b.fill>=50?'fill-mid':'fill-low'}" style="width:${b.fill}%"></i></div><small class="muted">${b.fill}% capacity</small></article>`).join('')}
function searchBin(){const q=$('binSearch').value.trim().toLowerCase();const b=state.bins.find(x=>x.id.toLowerCase()===q||x.department.toLowerCase().includes(q));$('binResult').innerHTML=b?`<strong>${b.id}</strong> · ${b.department}<br>Category: ${b.category} · Fill level: <strong>${b.fill}%</strong> · Status: <strong>${b.status}</strong>`:'<strong>Bin not found.</strong> Try B-101, B-102, B-103, B-104, B-105 or B-106.';renderBins()}
$('binSearch').addEventListener('input',renderBins);
function openRequestForm(){$('requestFormPanel').classList.remove('hidden');setDefaults()}function closeRequestForm(){$('requestFormPanel').classList.add('hidden')}
$('requestForm').addEventListener('submit',e=>{e.preventDefault();const item={id:'REQ-'+String(Date.now()).slice(-5),department:$('requestDepartment').value,bin:$('requestBin').value.toUpperCase(),priority:$('requestPriority').value,date:$('requestDate').value,status:'Pending'};state.requests.unshift(item);addAudit('Collection request created','Requests',item.id);saveState();e.target.reset();closeRequestForm();renderRequests();updateHeaderMetrics();showToast('Collection request created')});
function renderRequests(){const f=$('requestStatusFilter').value;const list=state.requests.filter(r=>f==='all'||r.status===f);$('requestTable').innerHTML=list.map(r=>`<tr><td><strong>${r.id}</strong></td><td>${r.department}</td><td>${r.bin}</td><td><span class="badge ${r.priority==='Urgent'?'danger':r.priority==='High'?'warning':'normal'}">${r.priority}</span></td><td>${r.date}</td><td><span class="badge ${r.status==='Collected'?'success':r.status==='Assigned'?'normal':'warning'}">${r.status}</span></td><td><button class="text-btn" onclick="advanceRequest('${r.id}')">${r.status==='Pending'?'Assign':r.status==='Assigned'?'Complete':'View'}</button></td></tr>`).join('')||emptyRow(7,'No requests match this filter')}
$('requestStatusFilter').addEventListener('change',renderRequests);
function advanceRequest(id){const r=state.requests.find(x=>x.id===id);if(!r)return;if(r.status==='Pending')r.status='Assigned';else if(r.status==='Assigned')r.status='Collected';addAudit(`Request ${r.status.toLowerCase()}`,'Requests',id);saveState();renderRequests();updateHeaderMetrics();showToast(`${id} marked ${r.status}`)}
function renderTasks(){$('taskGrid').innerHTML=state.tasks.map(t=>`<article class="task-card"><div class="task-top"><span>${t.id}</span><span class="badge ${t.priority==='Urgent'?'danger':t.priority==='High'?'warning':'normal'}">${t.priority}</span></div><h3>${t.title}</h3><p>${t.department} · ${t.assignee}</p><span class="badge ${t.status==='Completed'?'success':t.status==='In progress'?'normal':'warning'}">${t.status}</span>${t.status!=='Completed'?`<button class="outline-btn" onclick="completeTask('${t.id}')">✓ Mark complete</button>`:'<button class="outline-btn" disabled>Completed</button>'}</article>`).join('')}
function completeTask(id){const t=state.tasks.find(x=>x.id===id);if(!t)return;t.status='Completed';addAudit('Task completed','Tasks',id);saveState();renderTasks();updateHeaderMetrics();showToast('Task marked complete')}
function createDemoTask(){const id='TSK-'+String(Date.now()).slice(-3);state.tasks.push({id,title:'New inspection task',department:'Emergency',priority:'Normal',assignee:'Collection Team',status:'Open'});addAudit('Task created','Tasks',id);saveState();renderTasks();showToast('Task added')}
function renderDashboard(){updateHeaderMetrics();renderChart();renderDonut();renderAlerts();renderDepartments();renderActivity();updateNotifications()}
function updateHeaderMetrics(){const total=state.waste.filter(w=>w.date===today()).reduce((s,w)=>s+w.quantity,0);const full=state.bins.filter(b=>b.fill>=85).length;const pending=state.requests.filter(r=>r.status!=='Collected').length;const completed=state.tasks.filter(t=>t.status==='Completed').length;$('totalWaste').textContent=total.toFixed(1)+' kg';$('fullBins').textContent=full;$('pendingRequests').textContent=pending;$('completedTasks').textContent=completed;$('donutTotal').textContent=Math.round(total)}
function renderChart(){const base=[82,96,74,118,103,91,128];const values=base.map((v,i)=>v+(state.waste.filter(w=>w.date===today()).reduce((s,w)=>s+w.quantity,0)-128)/5*(i===6?1:.2));const max=Math.max(...values);$('wasteChart').innerHTML=values.map((v,i)=>`<div class="chart-col"><div class="chart-bar-wrap"><i class="chart-bar" style="height:${Math.max(8,(v/max)*100)}%" title="${v.toFixed(0)} kg"></i></div><strong>${Math.round(v)} kg</strong><small>${['Mon','Tue','Wed','Thu','Fri','Sat','Today'][i]}</small></div>`).join('')}
function categoryTotals(){return ['Yellow','Red','Blue','White'].map(c=>({c,v:state.waste.filter(w=>w.date===today()&&w.category===c).reduce((s,w)=>s+w.quantity,0)}))}
function renderDonut(){const vals=categoryTotals(),total=vals.reduce((s,x)=>s+x.v,0)||1,colors=['var(--primary)','var(--danger)','var(--info)','#94a3b8'];let start=0;const stops=vals.map((x,i)=>{const end=start+x.v/total*100;const part=`${colors[i]} ${start}% ${end}%`;start=end;return part}).join(',');$('categoryDonut').querySelector('.donut').style.background=`conic-gradient(${stops})`;$('categoryLegend').innerHTML=vals.map((x,i)=>`<div class="legend-row"><span><i style="background:${colors[i]}"></i>${x.c}</span><strong>${x.v.toFixed(1)} kg</strong></div>`).join('')}
function renderAlerts(){const alerts=[];state.bins.filter(b=>b.fill>=85).forEach(b=>alerts.push({type:'danger',title:`${b.id} is ${b.fill}% full`,text:`${b.department} · ${b.category} category`}));state.requests.filter(r=>r.status==='Pending').slice(0,2).forEach(r=>alerts.push({type:r.priority==='Urgent'?'danger':'warning',title:`${r.id} awaiting pickup`,text:`${r.department} · ${r.priority} priority`}));if(!alerts.length)alerts.push({type:'success',title:'No critical alerts',text:'All monitored workflows are within normal limits.'});$('alertCount').textContent=alerts.length;$('alertsList').innerHTML=alerts.slice(0,5).map(a=>`<div class="alert-item ${a.type}"><div><strong>${a.title}</strong><span>${a.text}</span></div></div>`).join('')}
function renderDepartments(){const depts=['Laboratory','Ward A','Ward B','Operation Theatre','ICU','Emergency'];const vals=depts.map(d=>({d,v:state.waste.filter(w=>w.date===today()&&w.department===d).reduce((s,w)=>s+w.quantity,0)}));const max=Math.max(...vals.map(x=>x.v),1);$('departmentBars').innerHTML=vals.map(x=>`<div class="dept-row"><span>${x.d}</span><div class="dept-track"><i style="width:${Math.max(3,x.v/max*100)}%"></i></div><strong>${x.v.toFixed(0)}kg</strong></div>`).join('')}
function renderActivity(){const items=[...state.waste.slice(0,5).map(w=>({time:w.time,activity:'Waste entry',department:w.department,details:`${w.category} · ${w.quantity} kg`,status:w.status})),...state.requests.slice(0,3).map(r=>({time:r.date,activity:'Collection request',department:r.department,details:`${r.bin} · ${r.priority}`,status:r.status}))].slice(0,7);$('activityTable').innerHTML=items.map(x=>`<tr><td>${x.time}</td><td><strong>${x.activity}</strong></td><td>${x.department}</td><td>${x.details}</td><td><span class="badge ${x.status==='Collected'||x.status==='Completed'?'success':x.status==='Assigned'?'normal':'warning'}">${x.status}</span></td></tr>`).join('')}
function renderReports(){const total=state.waste.reduce((s,w)=>s+w.quantity,0),avg=state.waste.length?total/state.waste.length:0,col=state.requests.length?state.requests.filter(r=>r.status==='Collected').length/state.requests.length*100:0;$('reportTotal').textContent=total.toFixed(1)+' kg';$('reportAverage').textContent=avg.toFixed(1)+' kg';$('reportRate').textContent=Math.round(col)+'%';const vals=categoryTotals(),max=Math.max(...vals.map(x=>x.v),1);$('reportBars').innerHTML=vals.map(x=>`<div class="report-row"><strong>${x.c}</strong><div class="report-track"><i style="width:${x.v/max*100}%"></i></div><span>${x.v.toFixed(1)} kg</span></div>`).join('');$('summaryGrid').innerHTML=[['Waste records',state.waste.length],['Open requests',state.requests.filter(r=>r.status!=='Collected').length],['Bins ≥85%',state.bins.filter(b=>b.fill>=85).length],['Tasks completed',state.tasks.filter(t=>t.status==='Completed').length],['Active users',state.users.filter(u=>u.status==='Active').length],['Audit events',state.audit.length]].map(x=>`<div class="summary-item"><strong>${x[1]}</strong><span>${x[0]}</span></div>`).join('')}
function renderUsers(){$('userTable').innerHTML=state.users.map(u=>`<tr><td><strong>${u.name}</strong></td><td>${u.role}</td><td><span class="badge success">${u.status}</span></td><td>${u.last}</td></tr>`).join('')}
function openUserForm(){$('userFormPanel').classList.remove('hidden')}function closeUserForm(){$('userFormPanel').classList.add('hidden')}
$('userForm').addEventListener('submit',e=>{e.preventDefault();const u={name:$('newUserName').value,role:$('newUserRole').value,status:'Active',last:'Just now'};state.users.unshift(u);addAudit('User added','Users',u.name);saveState();e.target.reset();closeUserForm();renderUsers();showToast('User added successfully')});
function renderAudit(){$('auditTable').innerHTML=state.audit.map(a=>`<tr><td>${a.time}</td><td>${a.user}</td><td>${a.action}</td><td>${a.module}</td><td>${a.ref}</td></tr>`).join('')||emptyRow(5,'No audit events')}
function clearAudit(){if(confirm('Clear the demo audit log?')){state.audit=[];saveState();renderAudit();showToast('Audit log cleared')}}
function downloadReport(){const rows=[['ID','Department','Category','Quantity kg','Date','Time','Bin','Status'],...state.waste.map(w=>[w.id,w.department,w.category,w.quantity,w.date,w.time,w.bin,w.status])];const csv=rows.map(r=>r.map(v=>`"${String(v).replaceAll('"','""')}"`).join(',')).join('\n');const blob=new Blob([csv],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`biotrack-report-${today()}.csv`;a.click();URL.revokeObjectURL(url);addAudit('Report exported','Reports','CSV');saveState();showToast('CSV report exported')}
function printReport(){window.print()}
function updateNotifications(){const alerts=state.bins.filter(b=>b.fill>=85).map(b=>({title:`${b.id} needs pickup`,text:`${b.department} is ${b.fill}% full.`}));$('notificationCount').textContent=alerts.length;$('notificationList').innerHTML=(alerts.length?alerts:[{title:'All clear',text:'No new critical notifications.'}]).map(a=>`<div class="notification-item"><strong>${a.title}</strong><span>${a.text}</span></div>`).join('')}
$('notificationBtn').addEventListener('click',()=>{$('notificationPanel').classList.toggle('hidden');updateNotifications()});function markNotificationsRead(){$('notificationCount').textContent='0';$('notificationPanel').classList.add('hidden')}
$('globalSearchBtn').addEventListener('click',openSearch);function openSearch(){$('searchModal').classList.remove('hidden');$('globalSearch').value='';renderSearch('');setTimeout(()=>$('globalSearch').focus(),50)}function closeSearch(){$('searchModal').classList.add('hidden')}function renderSearch(q){const pages=[['Dashboard','dashboard'],['Waste Entry','waste'],['Bin Tracking','bins'],['Collection Requests','requests'],['Tasks','tasks'],['Analytics & Reports','reports'],['User Management','users'],['Audit Log','audit'],['Settings','settings']];const qq=q.toLowerCase();const matches=pages.filter(p=>p[0].toLowerCase().includes(qq));const bins=state.bins.filter(b=>`${b.id} ${b.department}`.toLowerCase().includes(qq)).map(b=>[b.id,'bins']);$('searchResults').innerHTML=[...matches,...bins].slice(0,10).map(x=>`<button class="search-result" onclick="goSearch('${x[1]}')"><strong>${x[0]}</strong><span>Open</span></button>`).join('')||'<div class="muted">No results found.</div>'}function goSearch(page){closeSearch();showPage(page)}$('globalSearch').addEventListener('input',e=>renderSearch(e.target.value));document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openSearch()}if(e.key==='Escape')closeSearch()});
async function resetDemoData(){if(confirm('Reset all BioTrack demo data to the original sample dataset?')){state=clone(defaultState);state.role='supervisor';state.userName='System Admin';saveState();applyTheme();applyRolePermissions();showPage('dashboard');showToast('Demo data reset and synced')}}
function emptyRow(cols,text){return `<tr><td colspan="${cols}" class="muted">${text}</td></tr>`}
window.addEventListener('load',async()=>{applyTheme();setDefaults();const ok=await hydrateFromServer();state.role='';state.userName='';if(ok)showToast('Connected to BioTrack database');updateNotifications();});
