import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { DashboardData, Envelope, Escalation, Meeting, Piap, Summary } from './models';
@Injectable({providedIn:'root'})
export class Api {
 private http = inject(HttpClient);
 private base = ((window as Window & {CR_CONFIG?:{apiBase:string}}).CR_CONFIG?.apiBase ?? '').replace(/\/$/,'');
 private get<T>(path:string, filters:Record<string,string>={}) {
  let params=new HttpParams(); for(const [key,value] of Object.entries(filters)) if(value) params=params.set(key,value);
  return this.http.get<T>(this.base+path,{params});
 }
 health(){return this.get<{status:string}>('/health')}
 dashboard(id:string,days:string){return this.get<DashboardData>('/api/dashboard/'+encodeURIComponent(id),{dias:days})}
 meetings(filters:Record<string,string>){return this.get<Envelope<Meeting>>('/api/reunioes',filters)}
 summary(id:string){return this.get<Summary>('/api/reunioes/'+encodeURIComponent(id)+'/resumo')}
 piaps(filters:Record<string,string>){return this.get<Envelope<Piap>>('/api/piaps',filters)}
 escalations(filters:Record<string,string>){return this.get<Envelope<Escalation>>('/api/escalonamentos',filters)}
}
