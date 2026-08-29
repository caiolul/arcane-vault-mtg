export async function api<T>(path:string,init?:RequestInit):Promise<T>{
  const response=await fetch(`/api${path}`,init);const text=await response.text();let data:any=null;
  if(text)try{data=JSON.parse(text)}catch{}
  if(!response.ok)throw new Error(data?.detail||data?.error||text.trim()||`Erro HTTP ${response.status}`);
  return data as T;
}
export const json=<T>(path:string,method:string,body:unknown)=>api<T>(path,{method,headers:{"content-type":"application/json"},body:JSON.stringify(body)});
