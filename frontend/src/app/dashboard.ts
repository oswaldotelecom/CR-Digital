import { Component, inject, signal, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Api } from './api';
import { DashboardData, Snapshot } from './models';
import { Badge, Resource, State } from './shared';
@Component({standalone:true,imports:[CommonModule,State,Badge],changeDetection: ChangeDetectionStrategy.Eager,
template:`
<div class="page-head"><div><div class="eyebrow">MONITORAMENTO DE PERFORMANCE</div><h1>Visão operacional</h1><p>Acompanhe a eficiência e os desvios da unidade industrial.</p></div><span class="tag">Indicadores industriais</span></div>
<form class="filters" (submit)="$event.preventDefault();load(plant.value,days.value)">
<label>Identificador da planta<input #plant type="number" min="1" required value="1"></label><label>Snapshots<select #days><option value="10">10 registros</option><option value="20">20 registros</option><option value="30">30 registros</option></select></label><button class="primary">Consultar</button><small>Consulta por ID · sem catálogo de plantas na API</small></form>
<cr-state [loading]="r.loading()" [error]="r.error()" [empty]="!!r.data() && !r.data()?.snapshots?.length" (retry)="r.retry()">
@if(r.data();as d){<div class="section-head"><div><h2>{{d.planta.nome}}</h2><p>{{d.planta.codigo}} · Último snapshot: {{d.snapshots[0]?.periodo}}</p></div><cr-badge [label]="$safeNavigationMigration(d.snapshots[0]?.tendencia)"/></div>
<div class="kpi-grid">@for(k of keys;track k.key){<article class="kpi"><span>{{k.label}}</span><strong>{{value(d.snapshots[0],k.key) | number:'1.2-2'}}<small>%</small></strong><svg viewBox="0 0 240 70" role="img" [attr.aria-label]="'Histórico de '+k.label"><path d="M0 65 H240 M0 35 H240 M0 5 H240" stroke="#e4e8ed" fill="none"/><polyline [attr.points]="points(d.snapshots,k.key)" fill="none" [attr.stroke]="k.color" stroke-width="3" stroke-linejoin="round"/></svg><small>{{d.snapshots.length}} snapshots · escala própria</small></article>}</div>
<section class="panel"><div class="section-head"><div><h2>Medições detalhadas</h2><p>Selecione um snapshot · medições retornadas, sem agregação arbitrária.</p></div><label class="snapshot-select">Snapshot <select (change)="detail.set(+snapshot.value)" #snapshot>@for(s of d.snapshots;track s.id;let i=$index){<option [value]="i" [selected]="detail()===i">{{s.periodo}} · #{{s.id}}</option>}</select></label></div><div class="table-wrap"><table><thead><tr><th>Indicador</th><th>Realizado</th><th>Meta</th><th>Acumulado</th><th>Efetivo</th><th>Override</th><th>Status</th></tr></thead><tbody>@for(k of d.snapshots[detail()]?.kpis;track $index){<tr><td><b>{{k.nome}}</b><small>{{k.tipo_periodo || '—'}} · {{k.origem}}</small></td><td>{{k.real}} {{k.unidade}}</td><td>{{k.meta ?? '—'}}</td><td>{{k.acumulado}}</td><td>{{k.valor_efetivo ?? '—'}}</td><td>{{k.override_valor ?? '—'}}</td><td><cr-badge [label]="k.semaforo"/></td></tr>}</tbody></table></div></section>
<section class="panel"><h2>Histórico de snapshots</h2><div class="table-wrap"><table><thead><tr><th>Período</th><th>Delay (%)</th><th>Speed Loss (%)</th><th>Waste (%)</th><th>OEE (%)</th><th>Tendência</th><th>Recalculado</th></tr></thead><tbody>@for(s of d.snapshots;track s.id){<tr><td>{{s.periodo}}</td><td>{{s.delay}}</td><td>{{s.speed_loss}}</td><td>{{s.waste}}</td><td>{{s.oee}}</td><td>{{s.tendencia}}</td><td>{{s.recalculado?'Sim':'Não'}}</td></tr>}</tbody></table></div></section>}
</cr-state>`})
export class Dashboard { api=inject(Api); r=new Resource<DashboardData>();detail=signal(0);keys=[{key:'delay',label:'Delay',color:'#e97937'},{key:'speed_loss',label:'Speed Loss',color:'#cc5261'},{key:'waste',label:'Waste',color:'#b79532'},{key:'oee',label:'OEE',color:'#198b81'}] as const;
 constructor(){this.load('1','10')} load(id:string,days:string){this.detail.set(0);this.r.load(()=>this.api.dashboard(id,days))}
 value(s:Snapshot|undefined,k:typeof this.keys[number]['key']){return s?.[k]??null}
 points(s:Snapshot[],k:typeof this.keys[number]['key']){const a=[...s].reverse().map(x=>x[k]);const max=Math.max(...a,1);return a.map((v,i)=>[i*240/Math.max(a.length-1,1),65-v/max*60].join(',')).join(' ')}
}
