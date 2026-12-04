import { Component, inject, signal, ChangeDetectionStrategy } from '@angular/core';
import { ActivatedRoute,RouterLink } from '@angular/router';
import { Api } from './api';
import { Summary } from './models';
import { Badge,Records,Resource,State } from './shared';
@Component({standalone:true,imports:[RouterLink,Badge,State,Records],changeDetection: ChangeDetectionStrategy.Eager,
template:`
<a class="back" routerLink="/reunioes">← Reuniões</a><div class="page-head"><div><div class="eyebrow">ATA DE ROTINA</div><h1>Resumo da reunião #{{id}}</h1><p>Histórico consolidado do ritual operacional.</p></div></div>
<cr-state [loading]="r.loading()" [error]="r.error()" (retry)="r.retry()">
@if(r.data();as d){<section class="panel summary-top"><div><span class="level">{{d.reuniao.nivel}}</span><h2>{{d.reuniao.planta?.nome || d.reuniao.planta_nome || d.reuniao.planta_id}}</h2><p>{{d.reuniao.data_reuniao}} · {{d.reuniao.dia_semana}}</p></div><cr-badge [label]="d.reuniao.status"/></section>
<div class="tab-bar" aria-label="Seções da reunião">@for(tab of tabs;track tab){<button [class.selected]="selected()===tab" [attr.aria-pressed]="selected()===tab" (click)="selected.set(tab)">{{tab}}</button>}</div>
<section class="panel"><h2>{{selected()}}</h2>
@switch(selected()){
 @case('Visão geral'){<p>{{d.reuniao.resumo_texto}}</p><div class="facts"><div><small>Início</small><b>{{d.reuniao.inicio}}</b></div><div><small>Fim</small><b>{{d.reuniao.fim}}</b></div><div><small>Timer geral (segundos)</small><b>{{d.reuniao.campo_timer_segundos}}</b></div><div><small>Total dos pilares (segundos)</small><b>{{d.tempo_total_pilares_segundos}}</b></div></div>}
 @case('Participantes'){<cr-records [rows]="d.participantes"/>}
 @case('Pilares'){<cr-records [rows]="d.pilares"/>}
 @case('Indicadores'){<cr-records [rows]="d.indicadores"/>}
 @case('PIAPS'){<cr-records [rows]="d.piaps"/>}
 @case('Planos de ação'){<cr-records [rows]="d.planos_acao"/>}
 @case('Comentários'){<cr-records [rows]="d.comentarios"/>}
}</section>}</cr-state>`})
export class SummaryPage {api=inject(Api);r=new Resource<Summary>();id=inject(ActivatedRoute).snapshot.paramMap.get('id')||'';tabs=['Visão geral','Participantes','Pilares','Indicadores','PIAPS','Planos de ação','Comentários'];selected=signal(this.tabs[0]);constructor(){this.r.load(()=>this.api.summary(this.id))}}
