import React,{lazy,Suspense,useEffect,useState} from 'react';
import{createRoot}from'react-dom/client';
import{BrowserRouter,Link,useNavigate,useLocation}from'react-router-dom';
import{ArrowUpRight,Search,CalendarDays,MapPin,LogOut,Compass,Zap,Menu,X,ExternalLink,Eye,EyeOff,Clock3}from'lucide-react';
import{api,getEventDetails,posterSrc}from'./api.js';
import{ConfirmDialog}from'./ConfirmDialog.jsx';
import'./style.css';

const Organiser=lazy(()=>import('./AdminPages.jsx').then(module=>({default:module.Organiser})));
const Admin=lazy(()=>import('./AdminPages.jsx').then(module=>({default:module.Admin})));
const AdminAccounts=lazy(()=>import('./AdminPages.jsx').then(module=>({default:module.AdminAccounts})));

function RouteLoading(){return <main className="page" role="status">Loading page...</main>}

function useAuth(){const[user,setUser]=useState(()=>JSON.parse(localStorage.getItem('hp_user')||'null'));function setSession(d){localStorage.setItem('hp_token',d.access_token);localStorage.setItem('hp_user',JSON.stringify(d.user));setUser(d.user)}function logout(){localStorage.removeItem('hp_token');localStorage.removeItem('hp_user');setUser(null)}return{user,setSession,logout}}
function App(){
  const auth=useAuth();
  return <>
    <Header auth={auth}/>
    <div><Suspense fallback={<RouteLoading/>}><RoutesView auth={auth}/></Suspense></div>
    <Footer/>
  </>;
}

const contacts=[
  {name:'Harsha',phone:'+919886959537'},
  {name:'Pratiksha',phone:'+918838588422'},
  {name:'Madhav',phone:'+919360989726'}
];

function Footer(){
  return <footer>
    <h2>For any query, contact us</h2>
    <address className="footer-contacts">
      {contacts.map(({name,phone})=>(
        <a key={phone} href={`tel:${phone}`}><strong>{name}</strong> <span>{phone}</span></a>
      ))}
    </address>
    Sri Ramachandra Faculty of Engineering & Technology <span>•</span> HackPulse
  </footer>;
}
function Header({auth}){const[open,setOpen]=useState(false),[signoutConfirm,setSignoutConfirm]=useState(false);const navigate=useNavigate();return <><header className="topbar"><Link to="/" className="brand"><span className="brandmark"><Zap size={19} fill="currentColor"/></span>hack<span>pulse</span></Link><button className="mobile-menu" onClick={()=>setOpen(!open)}>{open?<X/>:<Menu/>}</button><nav className={open?'nav open':'nav'}><Link to="/explore" onClick={()=>setOpen(false)}>Explore</Link>{auth.user?.role==='admin'&&<Link to="/organiser">Post hackathons</Link>}{auth.user?.role==='admin'&&<Link to="/admin">Admin</Link>}{auth.user?<><span className="nav-user">{auth.user.name.split(' ')[0]}</span><button className="btn ghost small" onClick={()=>setSignoutConfirm(true)}><LogOut size={15}/> Sign out</button></>:<><Link to="/login">Log in</Link></>}</nav></header>{signoutConfirm&&<ConfirmDialog title="Sign out?" message="Are you sure you want to sign out of your HackPulse account?" confirmLabel="Sign out" onCancel={()=>setSignoutConfirm(false)} onConfirm={()=>{auth.logout();setSignoutConfirm(false);setOpen(false);navigate('/')}}/>}</>}
function RoutesView({auth}){
  const path=useLocation().pathname;
  if(path==='/')return <Home/>;
  if(path==='/explore')return <Explore/>;
  if(path.startsWith('/hackathon/'))return <Detail key={path} id={path.split('/')[2]}/>;
  if(path==='/login'||path==='/signup')return <AuthPage auth={auth}/>;
  if(path==='/organiser')return <Organiser auth={auth}/>;
  if(path==='/admin/admins')return <AdminAccounts auth={auth}/>;
  if(path==='/admin')return <Admin auth={auth}/>;
  return <div className="empty-state">Page not found. <Link to="/">Go home</Link></div>;
}
function useEventList(path, delay=0){
  const [items,setItems]=useState(null);
  const [failed,setFailed]=useState(false);
  const [attempt,setAttempt]=useState(0);

  useEffect(()=>{
    const controller=new AbortController();
    let mounted=true;
    let timeout;
    setFailed(false);

    async function load(){
      timeout=window.setTimeout(()=>controller.abort(),25000);
      try{
        const hackathons=await api(path,{anonymous:true,signal:controller.signal});
        if(!Array.isArray(hackathons))throw new Error('Invalid hackathon response');
        if(mounted)setItems(hackathons);
      }catch{
        if(mounted)setFailed(true);
      }finally{
        window.clearTimeout(timeout);
      }
    }

    const timer=delay ? window.setTimeout(load,delay) : undefined;
    if(!delay)load();
    return ()=>{
      mounted=false;
      window.clearTimeout(timer);
      window.clearTimeout(timeout);
      controller.abort();
    };
  },[path,delay,attempt]);

  function retry(){
    setFailed(false);
    setAttempt(current=>current+1);
  }
  return {items,failed,retry};
}

function Home(){
  const {items,failed,retry}=useEventList('/api/hackathons?limit=3&include_registration_count=false');

  return <><section className="hero"><div className="hero-glow"/><div className="eyebrow"><span className="pulse-dot"/> SRI RAMACHANDRA FACULTY OF ENGINEERING & TECHNOLOGY</div><h1>Find your next<br/><em>big breakthrough.</em></h1><p className="hero-copy">Discover hackathons, competitions and buildathons happening around your campus. One feed. More opportunities.</p><div className="hero-actions"><Link className="btn primary" to="/explore">Explore hackathons <ArrowUpRight size={17}/></Link></div><div className="hero-foot"><div className="avatar-stack"><i>H</i><i>A</i><i>C</i><i>+</i></div><span>A campus space for curious minds and creators</span></div><div className="hero-orb orb-one"/><div className="hero-orb orb-two"/></section><section className="section"><div className="section-head"><div><div className="eyebrow">DON'T MISS OUT</div><h2>Fresh opportunities<span>.</span></h2></div><Link className="text-link" to="/explore">View all <ArrowUpRight size={16}/></Link></div>
    {failed?<div className="empty-panel">
      <p role="status">Could not load opportunities.</p>
      <button type="button" className="btn secondary small" onClick={retry}>Try again</button>
    </div>:items===null?<p className="muted" role="status">Loading opportunities...</p>
    :items.length?<div className="cards compact">{items.map(h=><HackCard key={h.id} h={h}/>)}</div>
    :<div className="empty-panel"><div className="empty-icon"><Compass/></div><h3>The next opportunity starts here.</h3><p>Hackathons published by your campus community will show up here.</p><Link to="/explore" className="text-link">Explore the board <ArrowUpRight size={16}/></Link></div>}
  </section><section className="callout"><div><div className="eyebrow">HACKATHON PUBLISHING</div><h2>Hackathons for<br/>the campus community.</h2></div><Link className="btn light" to="/explore">Explore events <ArrowUpRight size={17}/></Link></section></>
}
function Explore(){
  const [q,setQ]=useState(''),[mode,setMode]=useState('All'),[sortBy,setSortBy]=useState('date_asc');
  const params=new URLSearchParams({include_registration_count:'false'});
  if(q)params.set('q',q);
  if(mode!=='All')params.set('mode',mode);
  if(sortBy!=='date_asc')params.set('sort_by',sortBy);
  const {items,failed,retry}=useEventList(`/api/hackathons?${params}`,q?200:0);
  return <main className="page"><div className="eyebrow">THE HACKPULSE BOARD</div><h1 className="page-title">Explore <em>hackathons.</em></h1><p className="page-sub">Find your next challenge, team-up or big idea.</p><div className="filters"><label className="searchbox"><Search size={18}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search hackathons..."/></label><label>Mode<select value={mode} onChange={e=>setMode(e.target.value)}><option>All</option><option>Online</option><option>Offline</option><option>Hybrid</option></select></label><label>Sort by<select value={sortBy} onChange={e=>setSortBy(e.target.value)}><option value="date_asc">Event date (soonest first)</option><option value="date_desc">Event date (latest first)</option><option value="name_asc">Name (A-Z)</option><option value="name_desc">Name (Z-A)</option><option value="registrations_desc">Student interest (most first)</option><option value="registrations_asc">Student interest (least first)</option></select></label></div>{failed?<div className="empty-panel"><p role="status">Could not load opportunities.</p><button className="btn secondary small" onClick={retry}>Try again</button></div>:items===null?<p className="muted">Loading opportunities...</p>:items.length?<div className="cards">{items.map(h=><HackCard h={h} key={h.id}/>)}</div>:<div className="empty-panel"><h3>No hackathons found</h3><p>Try another search or check back soon.</p></div>}</main>;
}
function HackCard({h}){
  function preloadDetails(){
    getEventDetails(h.id).catch(()=>{});
  }
  return <Link to={`/hackathon/${h.id}`} state={{preview:h}} className="hack-card"
    onPointerEnter={preloadDetails} onFocus={preloadDetails}>
    <div className="card-art">{h.poster_url&&<img className="card-poster" src={posterSrc(h.poster_url)} alt="" loading="lazy" decoding="async"/>}<span className="tag">{h.category}</span><span className="card-arrow"><ArrowUpRight/></span></div><div className="card-content"><div className="card-organiser">{h.organiser_name}</div><h3>{h.title}</h3><p>{(h.description||'').slice(0,112)}{h.description?.length>112?'…':''}</p><div className="card-meta"><span><CalendarDays size={14}/>{h.event_date||'Date TBA'}</span><span><MapPin size={14}/>{h.mode}</span></div><div className="card-bottom"><span className="deadline">{h.deadline?`Apply by ${h.deadline}`:'Registration details inside'}</span><span className="view-link">Details <ArrowUpRight size={14}/></span></div></div>
  </Link>;
}
function Detail({id}){
  const preview=useLocation().state?.preview;
  const [details,setDetails]=useState(null);
  const [loadError,setLoadError]=useState('');
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),[showInterest,setShowInterest]=useState(false),[invalidIdOpen,setInvalidIdOpen]=useState(false);
  const h=details || (String(preview?.id)===id ? preview : null);
  const [form,setForm]=useState({student_name:'',email:'',phone:'',department:'',year:'',student_unique_id:'',consent:false});
  useEffect(()=>{
    if(!id || id==='undefined')return;
    let active=true;
    getEventDetails(id).then(event=>{
      if(active)setDetails(event);
    }).catch(reason=>{
      if(active)setLoadError(reason.message);
    });
    return ()=>{active=false;};
  },[id]);
  async function registerAndContinue(e){
    e.preventDefault();setError('');
    if(!/^E(?:01|02|03|05|06)[0-9]{5}$/.test(form.student_unique_id.trim().toUpperCase())){setInvalidIdOpen(true);return}
    setBusy(true);
    try{
      const receipt=await api(`/api/hackathons/${id}/interest?continue_to_registration=true`,{method:'POST',body:JSON.stringify({...form,student_unique_id:form.student_unique_id.trim().toUpperCase()})});
      const result=receipt.url ? receipt : await api(`/api/hackathons/${id}/go`,{headers:{'X-Interest-Token':receipt.access_token}});
      window.location.assign(result.url);
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  if(!id||id==='undefined')return <main className="page"><h2>That hackathon link is invalid.</h2><Link to="/explore" className="text-link">Back to hackathons</Link></main>;
  if(loadError)return <main className="page"><div className="error">{loadError}</div><Link to="/explore" className="text-link">Back to explore</Link></main>;
  if(!h)return <main className="page">Loading hackathon details...</main>;
  return <main className="page detail-page"><Link to="/explore" className="back-link">Back to explore</Link><div className="detail-layout"><article><div className="eyebrow">{h.category} | {h.mode}</div><h1 className="page-title">{h.title}</h1><p className="page-sub">Organised by {h.organiser_name}</p>{h.poster_url&&<img className="detail-poster" src={posterSrc(h.poster_url)} alt="Hackathon poster" decoding="async" fetchPriority="high"/>}<div className="detail-box"><h3>About this hackathon</h3><p className="detail-description">{h.description}{!details&&h.description?.length===120?'…':''}</p>{!details&&<p role="status" className="muted">Loading full details...</p>}{h.eligibility&&<><h3>Eligibility</h3><p>{h.eligibility}</p></>}{h.team_size&&<><h3>Team size</h3><p>{h.team_size}</p></>}</div></article><aside className="apply-card"><span className="tag">HACKATHON DETAILS</span><h2>Ready to build?</h2><div className="detail-fact"><CalendarDays/><div><small>Event date</small><strong>{h.event_date||'To be announced'}</strong></div></div><div className="detail-fact"><Clock3/><div><small>Registration deadline</small><strong>{h.deadline||'Check organiser page'}</strong></div></div><div className="detail-fact"><MapPin/><div><small>Mode / venue</small><strong>{h.mode}{h.venue?` | ${h.venue}`:''}</strong></div></div>{h.prize&&<div className="detail-fact"><Zap/><div><small>Prize / rewards</small><strong>{h.prize}</strong></div></div>}<button className="btn primary full" onClick={()=>setShowInterest(true)}>Explore <ExternalLink size={16}/></button><p className="fineprint">You will enter your student details before continuing to the event's external registration page.</p></aside></div>{showInterest&&<div className="modal-backdrop" onClick={()=>setShowInterest(false)}><form className="auth-card interest-modal" onSubmit={registerAndContinue} onClick={e=>e.stopPropagation()}><button type="button" className="modal-close" onClick={()=>setShowInterest(false)}>Close</button><div className="eyebrow">STUDENT DETAILS</div><h2>Continue to registration.</h2><p className="muted">Your name, email, phone, department, year, and college student unique ID will be stored for platform admins to manage interest in this hackathon. After you submit, you will be redirected to the external event page.</p><label>Student name<input required minLength="2" maxLength="120" value={form.student_name} onChange={e=>setForm({...form,student_name:e.target.value})}/></label><label>Email<input required type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label><label>Phone number<input required type="tel" inputMode="numeric" pattern="[0-9]{10}" title="Enter exactly 10 digits" minLength="10" maxLength="10" value={form.phone} onChange={e=>setForm({...form,phone:e.target.value})}/></label><label>Department<input required minLength="2" maxLength="100" value={form.department} onChange={e=>setForm({...form,department:e.target.value})}/></label><label>Year<input required maxLength="30" value={form.year} onChange={e=>setForm({...form,year:e.target.value})}/></label><label>College student unique ID<input required maxLength="8" autoCapitalize="characters" title="Enter E followed by seven digits." value={form.student_unique_id} onChange={e=>setForm({...form,student_unique_id:e.target.value.toUpperCase()})}/></label><label className="consent"><input required type="checkbox" checked={form.consent} onChange={e=>setForm({...form,consent:e.target.checked})}/> I agree to share these details with HackPulse platform admins for this event.</label>{error&&<div className="error">{error}</div>}<div className="form-actions"><button type="button" className="btn secondary" onClick={()=>setShowInterest(false)}>Cancel</button><button disabled={busy} className="btn primary">{busy?'Saving...':'Submit and continue'} <ArrowUpRight size={16}/></button></div></form></div>}{invalidIdOpen&&<InfoDialog title="Incorrect college student ID" message="Please enter a valid college student unique ID." onClose={()=>setInvalidIdOpen(false)}/>}</main>;
}
function AuthPage({auth}){
  const nav=useNavigate(),[email,setEmail]=useState(''),[password,setPassword]=useState(''),[showPassword,setShowPassword]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  async function submit(e){e.preventDefault();setBusy(true);setError('');import('./AdminPages.jsx').catch(()=>{});try{const d=await api('/api/auth/login',{method:'POST',body:JSON.stringify({email,password})});auth.setSession(d);nav('/admin')}catch(e){setError(e.message)}finally{setBusy(false)}}
  return <main className="auth-wrap"><form className="auth-card" onSubmit={submit}><div className="eyebrow">ADMIN ACCESS</div><h1>Admin log in.</h1><p className="muted">Sign in with your admin ID and password.</p><label>Admin ID (email)<input name="email" type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<div className="password-input-wrap"><input name="password" type={showPassword?'text':'password'} required value={password} onChange={e=>setPassword(e.target.value)}/><button className="password-visibility" type="button" onClick={()=>setShowPassword(!showPassword)} aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword}>{showPassword?<EyeOff size={17}/>:<Eye size={17}/>}</button></div></label>{error&&<div className="error">{error}</div>}<button disabled={busy} className="btn primary full">{busy?'Please wait...':'Log in'} <ArrowUpRight size={16}/></button><p className="auth-switch">Admin account access only.</p></form></main>;
}
function InfoDialog({title,message,onClose}){return <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><section className="auth-card confirm-modal" role="alertdialog" aria-modal="true" aria-labelledby="info-title"><div className="eyebrow">CHECK YOUR DETAILS</div><h2 id="info-title">{title}</h2><p className="muted">{message}</p><div className="form-actions"><button type="button" className="btn primary" onClick={onClose}>OK</button></div></section></div>}

createRoot(document.getElementById('root')).render(<BrowserRouter><App/></BrowserRouter>);

if(import.meta.env.PROD&&'serviceWorker'in navigator){
  window.addEventListener('load',()=>{
    navigator.serviceWorker.register('/service-worker.js',{scope:'/'}).catch(error=>console.error('HackPulse service worker registration failed:',error));
  });
}

