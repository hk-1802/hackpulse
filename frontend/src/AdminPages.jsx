import React,{useEffect,useState} from 'react';
import{Link}from'react-router-dom';
import{Plus,LayoutDashboard,MousePointerClick,Eye}from'lucide-react';
import{api}from'./api.js';
import{ConfirmDialog}from'./ConfirmDialog.jsx';

export function Organiser({auth}){
  const [items,setItems]=useState([]),[show,setShow]=useState(false),[editingId,setEditingId]=useState(null),[message,setMessage]=useState(''),[posterError,setPosterError]=useState(''),[deleteTarget,setDeleteTarget]=useState(null),[deleteBusy,setDeleteBusy]=useState(false);
  const emptyForm=()=>({title:'',description:'',category:'General',poster_url:'',organiser_name:auth.user?.name||'',event_date:'',deadline:'',mode:'Offline',venue:'',eligibility:'',team_size:'',prize:'',registration_url:''});
  const [form,setForm]=useState(emptyForm);
  async function load(){try{setItems(await api('/api/organiser/hackathons'))}catch(e){setMessage(e.message)}}
  useEffect(()=>{if(auth.user?.role==='admin')load()},[]);
  function startCreate(){setEditingId(null);setForm(emptyForm());setMessage('');setPosterError('');setShow(true)}
  function startEdit(h){setEditingId(h.id);setForm({title:h.title,description:h.description,category:h.category,poster_url:h.poster_url||'',organiser_name:h.organiser_name,event_date:h.event_date||'',deadline:h.deadline||'',mode:h.mode,venue:h.venue||'',eligibility:h.eligibility||'',team_size:h.team_size||'',prize:h.prize||'',registration_url:h.registration_url});setMessage('');setPosterError('');setShow(true);window.scrollTo({top:0,behavior:'smooth'})}
  function selectPoster(e){const file=e.target.files?.[0];if(!file)return;setPosterError('');if(!file.type.startsWith('image/')){setPosterError('Choose an image file.');e.target.value='';return}if(file.size>2*1024*1024){setPosterError('Image must be 2 MB or smaller.');e.target.value='';return}const reader=new FileReader();reader.onload=()=>setForm(current=>({...current,poster_url:String(reader.result)}));reader.onerror=()=>setPosterError('The image could not be read. Try another file.');reader.readAsDataURL(file)}
  async function save(e){e.preventDefault();if(posterError){setMessage(posterError);return}try{await api(editingId?`/api/organiser/hackathons/${editingId}`:'/api/organiser/hackathons',{method:editingId?'PUT':'POST',body:JSON.stringify(form)});setMessage(editingId?'Hackathon details updated.':'Hackathon published on the student home page.');setShow(false);setEditingId(null);await load()}catch(e){setMessage(e.message)}}
  async function remove(){if(!deleteTarget)return;setDeleteBusy(true);try{await api(`/api/organiser/hackathons/${deleteTarget.id}`,{method:'DELETE'});setMessage('Hackathon and linked student interest records deleted.');setDeleteTarget(null);await load()}catch(e){setMessage(e.message)}finally{setDeleteBusy(false)}}
  if(!auth.user||auth.user.role!=='admin')return <NeedRole role="admin"/>;
  return <main className="page"><div className="dash-head"><div><div className="eyebrow">ADMIN HACKATHON STUDIO</div><h1 className="page-title">Your <em>broadcasts.</em></h1><p className="page-sub">Publish, edit, or remove hackathons.</p></div><button className="btn primary" onClick={startCreate}><Plus size={17}/> Post a hackathon</button></div>{message&&<div className="notice">{message}</div>}{show&&<form className="form-panel" onSubmit={save}><h2>{editingId?'Edit hackathon':'New hackathon listing'}</h2><div className="form-grid">{[['title','Hackathon title'],['organiser_name','Organiser / club'],['event_date','Event date'],['deadline','Registration deadline'],['mode','Mode'],['venue','Venue'],['team_size','Team size'],['prize','Prize / rewards'],['registration_url','External registration URL'],['eligibility','Eligibility']].map(([k,label])=><label key={k}>{label}{k==='mode'?<select value={form[k]} onChange={e=>setForm({...form,[k]:e.target.value})}>{['Offline','Online','Hybrid'].map(x=><option key={x}>{x}</option>)}</select>:<input required={['title','organiser_name','registration_url'].includes(k)} type={k==='event_date'||k==='deadline'?'date':'text'} value={form[k]} onChange={e=>setForm({...form,[k]:e.target.value})} placeholder={k==='registration_url'?'https://...':''}/>}</label>)}</div><label>Hackathon poster (optional, max 2 MB)<input type="file" accept="image/*" onChange={selectPoster}/><small className="muted">Choose an image from this device. Maximum file size: 2 MB.</small></label>{posterError&&<div className="error">{posterError}</div>}{form.poster_url&&<div className="poster-preview"><img src={form.poster_url} alt="Selected hackathon poster preview" decoding="async"/><button type="button" className="btn secondary small" onClick={()=>{setForm({...form,poster_url:''});setPosterError('')}}>Remove poster</button></div>}<label>Description<textarea rows="5" required value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label><div className="form-actions"><button type="button" className="btn secondary" onClick={()=>{setShow(false);setEditingId(null)}}>Cancel</button><button className="btn primary">{editingId?'Save changes':'Publish hackathon'}</button></div></form>}<div className="stats-row"><Stat icon={<LayoutDashboard/>} label="Total listings" value={items.length}/><Stat icon={<Eye/>} label="Total views" value={items.reduce((a,b)=>a+(b.views||0),0)}/><Stat icon={<MousePointerClick/>} label="Link clicks" value={items.reduce((a,b)=>a+(b.link_clicks||0),0)}/></div><h2 className="list-title">Hackathons</h2>{items.length?<div className="table-wrap"><table><thead><tr><th>Hackathon</th><th>Status</th><th>Views</th><th>Link clicks</th><th>Actions</th></tr></thead><tbody>{items.map(h=><tr key={h.id}><td><strong>{h.title}</strong><small>{h.category}</small></td><td><span className={`status ${h.status}`}>{h.status}</span></td><td>{h.views}</td><td>{h.link_clicks}</td><td className="row-actions"><button className="btn secondary small" onClick={()=>startEdit(h)}>Edit</button><button className="btn danger small" onClick={()=>setDeleteTarget(h)}>Delete</button></td></tr>)}</tbody></table></div>:<div className="empty-panel"><h3>No hackathons yet</h3><p>Post a hackathon to show it on the student home page.</p></div>}{deleteTarget&&<ConfirmDialog title="Delete hackathon?" message={`Delete “${deleteTarget.title}” and its student interest submissions? This cannot be undone.`} confirmLabel={deleteBusy?'Deleting...':'Delete hackathon'} busy={deleteBusy} onCancel={()=>setDeleteTarget(null)} onConfirm={remove}/>}</main>;
}
function Stat({icon,label,value}){return <div className="stat-card"><span>{icon}</span><div><strong>{value}</strong><small>{label}</small></div></div>}
const interestPageSize=50;

export function Admin({auth}){
  const [page,setPage]=useState(0);
  const [hackathonFilter,setHackathonFilter]=useState('');
  const [hackathonNames,setHackathonNames]=useState([]);
  const [results,setResults]=useState(null);
  const [loadError,setLoadError]=useState('');
  const [refresh,setRefresh]=useState(0);
  const [msg,setMsg]=useState('');
  const [deleteTarget,setDeleteTarget]=useState(null);
  const [deleteBusy,setDeleteBusy]=useState(false);
  const isAdmin=auth.user?.role==='admin';

  useEffect(()=>{
    if(!isAdmin)return;
    const controller=new AbortController();
    const params=new URLSearchParams({limit:interestPageSize,offset:page*interestPageSize});
    if(hackathonFilter)params.set('hackathon_title',hackathonFilter);
    setResults(null);
    setLoadError('');
    api(`/api/admin/interests?${params}`,{signal:controller.signal,cache:'no-store'}).then(data=>{
      if(controller.signal.aborted)return;
      setHackathonNames(data.hackathon_names);
      if(hackathonFilter && !data.hackathon_names.includes(hackathonFilter)){
        setHackathonFilter('');
        setPage(0);
      }else if(page>0 && !data.items.length){
        setPage(current=>current-1);
      }else{
        setResults(data);
      }
    }).catch(reason=>{
      if(!controller.signal.aborted)setLoadError(reason.message);
    });
    return ()=>controller.abort();
  },[isAdmin,page,hackathonFilter,refresh]);

  async function deleteInterest(){
    if(!deleteTarget)return;
    setDeleteBusy(true);
    setMsg('');
    try{
      await api(`/api/admin/interests/${encodeURIComponent(deleteTarget.submission_id)}`,{method:'DELETE'});
      if(results.items.length===1 && page>0)setPage(current=>current-1);
      setRefresh(current=>current+1);
      setMsg('Student interest entry deleted.');
      setDeleteTarget(null);
    }catch(reason){
      setMsg(reason.message);
    }finally{
      setDeleteBusy(false);
    }
  }
  if(!isAdmin)return <NeedRole role="admin"/>;
  return <main className="page"><div className="dash-head"><div><div className="eyebrow">PLATFORM CONTROL</div><h1 className="page-title">Admin <em>dashboard.</em></h1><p className="page-sub">Publish events and review student interest.</p></div><Link className="btn primary" to="/organiser">Post a hackathon <Plus size={16}/></Link></div>{msg&&<div className="notice">{msg}</div>}<Link className="btn secondary" to="/admin/admins">Manage admin accounts</Link><h2 className="list-title">Student interest</h2><p className="muted">Contact details are shown only to the platform admin.</p>
    {hackathonNames.length>0&&<div className="filters"><label>Filter by hackathon
      <select value={hackathonFilter} onChange={event=>{setHackathonFilter(event.target.value);setPage(0);}}>
        <option value="">All hackathons</option>
        {hackathonNames.map(name=><option key={name} value={name}>{name}</option>)}
      </select>
    </label></div>}
    {loadError&&<div className="notice" role="alert">{loadError} <button className="btn secondary small" onClick={()=>setRefresh(current=>current+1)}>Try again</button></div>}
    {!results&&!loadError&&<p className="muted" role="status">Loading student details...</p>}
    {results&&results.items.length===0&&<div className="empty-panel"><h3>No student interest yet</h3><p>Student details submitted for external registration will appear here.</p></div>}
    {results&&results.items.length>0&&<>
      <div className="table-wrap"><table><thead><tr><th>Student ID</th><th>Student</th><th>Email</th><th>Phone</th><th>Department</th><th>Year</th><th>Hackathon</th><th>Submitted</th><th>Actions</th></tr></thead><tbody>{results.items.map(student=><tr key={student.submission_id}><td>{student.student_unique_id||'Not provided'}</td><td>{student.student_name}</td><td>{student.email}</td><td>{student.phone}</td><td>{student.department||'Not provided'}</td><td>{student.year||'Not provided'}</td><td>{student.hackathon_title}</td><td>{student.created_at?new Date(student.created_at).toLocaleDateString():'?'}</td><td><button className="btn danger small" onClick={()=>setDeleteTarget(student)}>Delete</button></td></tr>)}</tbody></table></div>
      {(page>0||results.has_more)&&<div className="form-actions">
        <button className="btn secondary small" disabled={page===0} onClick={()=>setPage(current=>current-1)}>Previous</button>
        <span className="muted">Page {page+1}</span>
        <button className="btn secondary small" disabled={!results.has_more} onClick={()=>setPage(current=>current+1)}>Next</button>
      </div>}
    </>}
    {deleteTarget&&<ConfirmDialog title="Delete student interest?" message={`Delete ${deleteTarget.student_name}'s interest entry for ${deleteTarget.hackathon_title}? This will remove their saved contact details from the admin interest list.`} confirmLabel={deleteBusy?'Deleting...':'Delete entry'} busy={deleteBusy} onCancel={()=>setDeleteTarget(null)} onConfirm={deleteInterest}/>}
  </main>;
}
export function AdminAccounts({auth}){
  const [admins,setAdmins]=useState([]),[form,setForm]=useState({name:'',email:'',password:''}),[message,setMessage]=useState(''),[busy,setBusy]=useState(false),[passwordTarget,setPasswordTarget]=useState(null),[newPassword,setNewPassword]=useState(''),[confirmPassword,setConfirmPassword]=useState(''),[showNewPassword,setShowNewPassword]=useState(false),[passwordBusy,setPasswordBusy]=useState(false),[deleteConfirmOpen,setDeleteConfirmOpen]=useState(false),[deleteOpen,setDeleteOpen]=useState(false),[deletePassword,setDeletePassword]=useState(''),[deletePhrase,setDeletePhrase]=useState(''),[showDeletePassword,setShowDeletePassword]=useState(false),[deleteBusy,setDeleteBusy]=useState(false);
  async function load(){try{setAdmins(await api('/api/admin/admins'))}catch(e){setMessage(e.message)}}
  useEffect(()=>{if(auth.user?.role==='admin')load()},[]);
  async function submit(e){e.preventDefault();setBusy(true);setMessage('');try{await api('/api/admin/admins',{method:'POST',body:JSON.stringify(form)});setForm({name:'',email:'',password:''});setMessage('Admin account created. Share the login details securely with that admin.');await load()}catch(e){setMessage(e.message)}finally{setBusy(false)}}
  async function savePassword(e){e.preventDefault();if(newPassword!==confirmPassword){setMessage('The passwords do not match.');return}setPasswordBusy(true);setMessage('');try{await api(`/api/admin/admins/${passwordTarget.id}/password`,{method:'PUT',body:JSON.stringify({password:newPassword})});setPasswordTarget(null);setNewPassword('');setConfirmPassword('');setMessage('Your password has been updated.')}catch(e){setMessage(e.message)}finally{setPasswordBusy(false)}}
  function beginDelete(){if(admins.length<=1){setMessage('The last admin account cannot be deleted.');return}setDeleteConfirmOpen(true);setMessage('')}
  async function deleteAccount(e){e.preventDefault();setDeleteBusy(true);setMessage('');try{await api('/api/admin/admins/me/delete',{method:'POST',body:JSON.stringify({password:deletePassword,confirmation:deletePhrase})});auth.logout();window.location.assign('/login')}catch(e){setMessage(e.message)}finally{setDeleteBusy(false)}}
  if(!auth.user||auth.user.role!=='admin')return <NeedRole role="admin"/>;
  return <main className="page"><Link className="back-link" to="/admin">Back to admin dashboard</Link><div className="eyebrow">PLATFORM CONTROL</div><h1 className="page-title">Manage <em>admins.</em></h1><p className="page-sub">Create admin accounts for trusted platform managers.</p>{message&&<div className="notice">{message}</div>}<section className="form-panel"><h2>Add an admin</h2><form onSubmit={submit}><div className="form-grid"><label>Full name<input required minLength="2" maxLength="120" value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/></label><label>Admin email<input required type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label><label>Temporary password<input required type="password" minLength="8" maxLength="128" autoComplete="new-password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/><small className="muted">Use at least 8 characters.</small></label></div><div className="form-actions"><button className="btn primary" disabled={busy}>{busy?'Creating...':'Create admin'}</button></div></form></section>{passwordTarget&&<section className="form-panel"><h2>Change your password</h2><p className="muted">Choose and confirm a new password.</p><form onSubmit={savePassword}><div className="form-grid"><label>New password<input required type={showNewPassword?'text':'password'} minLength="8" maxLength="128" autoComplete="new-password" value={newPassword} onChange={e=>setNewPassword(e.target.value)}/></label><label>Confirm new password<input required type={showNewPassword?'text':'password'} minLength="8" maxLength="128" autoComplete="new-password" value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)}/></label></div><label className="consent"><input type="checkbox" checked={showNewPassword} onChange={e=>setShowNewPassword(e.target.checked)}/> Show password</label><div className="form-actions"><button type="button" className="btn secondary" onClick={()=>{setPasswordTarget(null);setNewPassword('');setConfirmPassword('')}}>Cancel</button><button className="btn primary" disabled={passwordBusy}>{passwordBusy?'Saving...':'Update password'}</button></div></form></section>}{deleteOpen&&<section className="form-panel"><h2>Delete your admin account</h2><p className="muted">This cannot be undone. Any hackathons owned by your account will be transferred to another admin.</p><form onSubmit={deleteAccount}><div className="form-grid"><label>Type DELETE to confirm<input required value={deletePhrase} onChange={e=>setDeletePhrase(e.target.value)} autoComplete="off"/></label><label>Account password<input required type={showDeletePassword?'text':'password'} autoComplete="current-password" value={deletePassword} onChange={e=>setDeletePassword(e.target.value)}/></label></div><label className="consent"><input type="checkbox" checked={showDeletePassword} onChange={e=>setShowDeletePassword(e.target.checked)}/> Show password</label><div className="form-actions"><button type="button" className="btn secondary" onClick={()=>{setDeleteOpen(false);setDeletePassword('');setDeletePhrase('')}}>Cancel</button><button className="btn danger" disabled={deleteBusy||admins.length<=1}>{deleteBusy?'Deleting...':'Delete my account'}</button></div></form></section>}{deleteConfirmOpen&&<ConfirmDialog title="Delete your admin account?" message="Your hackathons will be transferred to another admin. You will confirm again and enter your account password before deletion." confirmLabel="Continue" onCancel={()=>setDeleteConfirmOpen(false)} onConfirm={()=>{setDeleteConfirmOpen(false);setDeleteOpen(true);setDeletePassword('');setDeletePhrase('');setShowDeletePassword(false)}}/>}<h2 className="list-title">Admin accounts</h2>{admins.length?<div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Actions</th></tr></thead><tbody>{admins.map(admin=><tr key={admin.id}><td>{admin.name}</td><td>{admin.email}</td><td>{admin.id===auth.user.id?<div className="row-actions"><button className="btn secondary small" onClick={()=>{setPasswordTarget(admin);setNewPassword('');setConfirmPassword('');setShowNewPassword(false);setMessage('')}}>Change my password</button>{admins.length>1?<button className="btn danger small" onClick={beginDelete}>Delete my account</button>:<span className="muted">Last admin account</span>}</div>:<span className="muted">Managed by this admin</span>}</td></tr>)}</tbody></table></div>:<div className="empty-panel"><p>No admin accounts found.</p></div>}</main>;
}
function NeedRole({role}){return <main className="auth-wrap"><div className="auth-card"><h2>Sign in as {role}</h2><p className="muted">This area is available to {role} accounts.</p><Link className="btn primary full" to="/login">Log in</Link></div></main>}
