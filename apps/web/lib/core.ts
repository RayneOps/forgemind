import { request } from "./api";
export type Design = Record<string,string|number|number[]|string[]>;
export type Revision = {id:string;design:Design;parent?:string;mode?:string;request:string;runs:string[]};
export type Case = {kOhm:number;case:number;V:number;trace:number[];outcome:string;error_V:number;reference_V:number;corner:number[]};
export type Card={source:string;url:string;limits:string;check:string;equation:string};
export type Proposal={status:string;reason?:string;design?:Design;spans?:Record<string,string>;issued?:number;token?:string;conversions?:Record<string,string>;defaults?:string[]};
export type Run = {series?:{time_s:number[];values:number[];unit:string};metrics?:Record<string,number>;verification?:{reference:number;error:number;tolerance:number;unit:string};solver_version?:string;id:string;status:string;verdict:string;numerical:string;physical:string;logs:string;closest?:number;selected?:number;checks?:Record<string,number|string>;files?:{format:string;sha256:string;size:number}[];cases?:Case[]};
export function client(project:string){
 const base="/projects/"+project+"/core";
 return {
  get:<T>(path:string)=>request<T>(base+path),
  post:<T>(path:string,data:unknown)=>request<T>(base+path,{method:"POST",body:JSON.stringify(data)}),
  file:async(id:string,format:string)=>{
   const url=(process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000/api")+base+"/runs/"+id+"/export?format="+format;
   const res=await fetch(url,{headers:{Authorization:"Bearer "+localStorage.getItem("forgemind_token")}});
   if(!res.ok)throw Error("Missing or damaged "+format+" file. Run again.");
   return res.blob();
  }
 };
}
