import { Component, Input, Output, EventEmitter, signal, DestroyRef, inject, ChangeDetectionStrategy } from '@angular/core';
import { Observable, Subscription } from 'rxjs';
import { CommonModule } from '@angular/common';
export class Resource<T> {
 data=signal<T|null>(null); loading=signal(false); error=signal('');
 private active?:Subscription; private last?:()=>Observable<T>;
 constructor(){inject(DestroyRef).onDestroy(()=>this.active?.unsubscribe())}
 load(fn:()=>Observable<T>){this.active?.unsubscribe();this.last=fn;this.loading.set(true);this.error.set('');this.data.set(null);
 this.active=fn().subscribe({next:v=>{this.data.set(v);this.loading.set(false)},error:e=>{this.loading.set(false);this.error.set(e.status===404?'Registro não encontrado.':'Não foi possível carregar os dados. Verifique a conexão e tente novamente.')}})}
 retry(){if(this.last)this.load(this.last)}
}
@Component({selector:'cr-state',standalone:true,changeDetection: ChangeDetectionStrategy.Eager,
template:`
 @if(loading){<div class="state" role="status"><span class="spinner"></span> Carregando dados…</div>}
 @else if(error){<div class="state error" role="alert"><strong>{{error}}</strong><button (click)="retry.emit()">Tentar novamente</button></div>}
 @else if(empty){<div class="state" role="status"><strong>Nenhum registro encontrado</strong><span>Revise os filtros e tente outra consulta.</span></div>}
 @else{<ng-content/>}
 `})
export class State { @Input() loading=false; @Input() error=''; @Input() empty=false; @Output() retry=new EventEmitter<void>(); }
@Component({selector:'cr-badge',standalone:true,changeDetection: ChangeDetectionStrategy.Eager,
template:'<span class="badge" [class]="tone">{{label || "Não informado"}}</span>'})
export class Badge { @Input() label?:string; get tone(){const s=(this.label||'').toUpperCase();return /VERDE|CONCLUI|PRESENTE|NO_PRAZO/.test(s)?'good':/VERMELHO|ATRASO|ABERTO/.test(s)?'bad':/AMARELO|ATENCAO|ANALISE|TRATATIVA/.test(s)?'warn':'neutral'} }
@Component({selector:'cr-records',standalone:true,imports:[CommonModule],changeDetection: ChangeDetectionStrategy.Eager,
template:`
 @if(!rows.length){<p class="muted">Nenhum registro disponível.</p>}
 @for(row of rows;track $index){<article class="record">
 @for(entry of entries(row);track entry[0]){<div><small>{{label(entry[0])}}</small><p>{{format(entry[1])}}</p></div>}
 </article>}
 `})
export class Records { @Input() rows:object[]=[]; entries(row:object){return Object.entries(row)} label(k:string){return k.replaceAll('_',' ')} format(v:unknown):string{if(v==null)return '—';if(typeof v==='boolean')return v?'Sim':'Não';if(typeof v==='object')return JSON.stringify(v,null,2);return String(v)} }
export const levels=['N1','N2','N3','N4','N5'];
