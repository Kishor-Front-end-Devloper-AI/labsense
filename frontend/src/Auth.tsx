import {createContext,FormEvent,useContext,useEffect,useState,type ReactNode} from 'react'
import {Link,Navigate,useLocation,useNavigate} from 'react-router-dom'
import {api,API_BASE} from './api'
import './auth.css'

export type StaffUser={id:string,email:string,display_name:string,role:'admin'|'staff'}
type AuthStatus={setup_required:boolean,bootstrap_configured:boolean}
type Session={token:string,user:StaffUser}
type AuthContextValue={user:StaffUser|null,status:AuthStatus|null,ready:boolean,error:string,signIn:(session:Session)=>void,signOut:()=>Promise<void>}
const AuthContext=createContext<AuthContextValue|null>(null)

export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error('useAuth must be used inside AuthProvider');return value}

export function AuthProvider({children}:{children:ReactNode}){
 const [user,setUser]=useState<StaffUser|null>(null)
 const [status,setStatus]=useState<AuthStatus|null>(null)
 const [ready,setReady]=useState(false)
 const [error,setError]=useState('')
 useEffect(()=>{
  let cancelled=false
  const clear=()=>{sessionStorage.removeItem('labsense-session');setUser(null)}
  const expired=()=>clear()
  window.addEventListener('labsense-auth-expired',expired)
  ;(async()=>{
   try{
    const response=await fetch(`${API_BASE}/api/auth/status`)
    if(!response.ok)throw new Error(`API returned ${response.status}`)
    const nextStatus=await response.json() as AuthStatus
    if(cancelled)return
    setStatus(nextStatus)
    const token=sessionStorage.getItem('labsense-session')
    if(token){
     try{const result=await api<{user:StaffUser}>('/api/auth/me');if(!cancelled)setUser(result.user)}
     catch{clear()}
    }
   }catch(e){if(!cancelled)setError(e instanceof Error?e.message:'The LabSense API could not be reached.')}
   finally{if(!cancelled)setReady(true)}
  })()
  return()=>{cancelled=true;window.removeEventListener('labsense-auth-expired',expired)}
 },[])
 const signIn=(session:Session)=>{sessionStorage.setItem('labsense-session',session.token);setError('');setUser(session.user)}
 const signOut=async()=>{try{await api('/api/auth/logout',{method:'POST'})}catch{}sessionStorage.removeItem('labsense-session');setUser(null)}
 return <AuthContext.Provider value={{user,status,ready,error,signIn,signOut}}>{children}</AuthContext.Provider>
}

function AuthFrame({eyebrow,title,children}:{eyebrow:string,title:string,children:ReactNode}){
 return <main className="auth-page"><div className="auth-brand"><Link to="/" className="auth-logo"><span className="auth-mark"><i/><i/><i/><i/></span><span>lab<span>sense</span></span></Link><span className="auth-brand-note">College lab monitoring</span></div><section className="auth-card"><div className="auth-eyebrow">{eyebrow}</div><h1>{title}</h1>{children}</section><p className="auth-footer">LabSense collects only the device metrics selected by your college.</p></main>
}

function AuthError({message}:{message:string}){return message?<div className="auth-message auth-error" role="alert">{message}</div>:null}

function LoginPage(){
 const {signIn}=useAuth();const navigate=useNavigate();const [email,setEmail]=useState('');const [password,setPassword]=useState('');const [error,setError]=useState('');const [busy,setBusy]=useState(false)
 async function submit(event:FormEvent){event.preventDefault();setBusy(true);setError('');try{const result=await api<Session>('/api/auth/login',{method:'POST',body:JSON.stringify({email,password})});signIn(result);navigate('/app/dashboard',{replace:true})}catch(e){setError(e instanceof Error?e.message:'Could not sign in.')}finally{setBusy(false)}}
 return <AuthFrame eyebrow="STAFF ACCESS" title="Sign in to LabSense"><p className="auth-copy">Use your staff account to view the computers registered to your lab.</p><form className="auth-form" onSubmit={submit}><label>Email<input autoComplete="username" type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Password<input autoComplete="current-password" type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label><AuthError message={error}/><button className="auth-submit" disabled={busy}>{busy?'Signing in…':'Sign in'}</button></form><div className="auth-footnote">New staff need a one-time invite link from a LabSense administrator.</div></AuthFrame>
}

function SetupPage(){
 const {signIn}=useAuth();const navigate=useNavigate();const [bootstrapToken,setBootstrapToken]=useState('');const [email,setEmail]=useState('');const [name,setName]=useState('');const [password,setPassword]=useState('');const [confirm,setConfirm]=useState('');const [error,setError]=useState('');const [busy,setBusy]=useState(false)
 async function submit(event:FormEvent){event.preventDefault();setError('');if(password!==confirm){setError('The passwords do not match.');return}setBusy(true);try{const result=await api<Session>('/api/auth/setup',{method:'POST',body:JSON.stringify({bootstrap_token:bootstrapToken,email,display_name:name,password})});signIn(result);navigate('/app/dashboard',{replace:true})}catch(e){setError(e instanceof Error?e.message:'Setup could not be completed.')}finally{setBusy(false)}}
 return <AuthFrame eyebrow="FIRST-TIME SETUP" title="Create the lab administrator"><p className="auth-copy">This creates the first administrator account. Keep the setup code private; it is only used once.</p><form className="auth-form" onSubmit={submit}><label>One-time setup code<input autoComplete="off" type="password" value={bootstrapToken} onChange={e=>setBootstrapToken(e.target.value)} required minLength={32}/></label><label>Your name<input autoComplete="name" value={name} onChange={e=>setName(e.target.value)} required minLength={2} maxLength={100}/></label><label>Staff email<input autoComplete="email" type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Password <small>At least 12 characters</small><input autoComplete="new-password" type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={12} maxLength={128}/></label><label>Confirm password<input autoComplete="new-password" type="password" value={confirm} onChange={e=>setConfirm(e.target.value)} required minLength={12} maxLength={128}/></label><AuthError message={error}/><button className="auth-submit" disabled={busy}>{busy?'Creating account…':'Create administrator account'}</button></form></AuthFrame>
}

function SetupUnavailable(){return <AuthFrame eyebrow="SETUP REQUIRED" title="Ask the app deployer to finish setup"><p className="auth-copy">The first administrator can be created after a private setup code has been added to the backend environment as <code>LABSENSE_BOOTSTRAP_TOKEN</code>. The app has no pre-set staff password.</p></AuthFrame>}

function JoinPage(){
 const {signIn}=useAuth();const navigate=useNavigate();const path=window.location.pathname;const token=decodeURIComponent(path.slice('/join/'.length));const [email,setEmail]=useState('');const [name,setName]=useState('');const [password,setPassword]=useState('');const [confirm,setConfirm]=useState('');const [error,setError]=useState('');const [busy,setBusy]=useState(false)
 async function submit(event:FormEvent){event.preventDefault();setError('');if(password!==confirm){setError('The passwords do not match.');return}setBusy(true);try{const result=await api<Session>('/api/auth/invitations/accept',{method:'POST',body:JSON.stringify({token,email,display_name:name,password})});signIn(result);navigate('/app/dashboard',{replace:true})}catch(e){setError(e instanceof Error?e.message:'This invitation could not be accepted.')}finally{setBusy(false)}}
 return <AuthFrame eyebrow="STAFF INVITATION" title="Join your lab workspace"><p className="auth-copy">Create your personal staff account. This invite can be used once and expires after a short time.</p><form className="auth-form" onSubmit={submit}><label>Your name<input autoComplete="name" value={name} onChange={e=>setName(e.target.value)} required minLength={2} maxLength={100}/></label><label>Staff email<input autoComplete="email" type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Password <small>At least 12 characters</small><input autoComplete="new-password" type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={12} maxLength={128}/></label><label>Confirm password<input autoComplete="new-password" type="password" value={confirm} onChange={e=>setConfirm(e.target.value)} required minLength={12} maxLength={128}/></label><AuthError message={error}/><button className="auth-submit" disabled={busy}>{busy?'Creating account…':'Join workspace'}</button></form></AuthFrame>
}

export function AuthGate({children}:{children:ReactNode}){
 const {user,status,ready,error}=useAuth();const location=useLocation()
 if(!ready)return <AuthFrame eyebrow="CONNECTING" title="Opening your lab workspace"><p className="auth-copy">Checking staff access…</p></AuthFrame>
 if(error)return <AuthFrame eyebrow="SERVICE UNAVAILABLE" title="LabSense could not reach its API"><p className="auth-copy">{error}. Check the API deployment and reload this page.</p><p className="auth-footnote">API address: <code>{API_BASE||window.location.origin}</code></p><button className="auth-submit" onClick={()=>window.location.reload()}>Try again</button></AuthFrame>
 if(location.pathname.startsWith('/join/'))return <JoinPage/>
 if(status?.setup_required){if(!status.bootstrap_configured)return <SetupUnavailable/>;return location.pathname==='/setup'?<SetupPage/>:<Navigate to="/setup" replace/>}
 if(!user)return location.pathname==='/login'?<LoginPage/>:<Navigate to="/login" replace state={{from:location.pathname}}/>
 if(['/login','/setup','/'].includes(location.pathname))return <Navigate to="/app/dashboard" replace/>
 return children
}
