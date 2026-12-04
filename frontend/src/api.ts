export const API_BASE = (import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? 'http://localhost:8000' : '')).replace(/\/+$/,'')

export async function api<T>(path:string, init?:RequestInit):Promise<T>{
  let response:Response
  const token=sessionStorage.getItem('labsense-session')
  try {
    response=await fetch(`${API_BASE}${path}`,{
      ...init,
      headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`} : {}),...(init?.headers||{})}
    })
  } catch {
    throw new Error(`LabSense API is not reachable at ${API_BASE}. Check the API address and try again.`)
  }
  const body=await response.json().catch(()=>({detail:response.statusText}))
  if(response.status===401&&token){
    sessionStorage.removeItem('labsense-session')
    window.dispatchEvent(new Event('labsense-auth-expired'))
  }
  if(!response.ok) throw new Error(typeof body.detail==='string'?body.detail:`Request failed (${response.status}).`)
  return body as T
}
