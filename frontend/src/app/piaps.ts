import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Api } from './api';
import { Envelope,Piap } from './models';
import { Badge,Resource,State,Records } from './shared';
@Component({standalone:true,imports:[RouterLink,Badge,State,Records],changeDetection: ChangeDetectionStrategy.Eager,
template:`
<div class="page-head"><div><div class="eyebrow">DESVIOS OPERACIONAIS</div><h1>PIAPS</h1><p>Consulte problemas, contenções e evolução das tratativas.</p></div><span class="tag">Problema · Impacto · Ação</span></div>
<form class="filters" (submit)="$event.preventDefault();load(s.value,t.value)"><label>Status<select #s><option value="">Todos</option>@for(v of statuses;track v){<option>{{v}}</option>}</select></label><label>Top 3<select #t><option value="">Todos</option><option value="true">Somente Top 3</option><option value="false">Fora do Top 3</option></select></label><button class="primary">Aplicar filtros</button><button type="reset" (click)="load()">Limpar</button></form>
<cr-state [loading]="r.loading()" [error]="r.error()" [empty]="!!r.data() && !r.data()?.itens?.length" (retry)="r.retry()">
@if(r.data();as d){<div class="section-head"><div><h2>{{d.total}} problemas retornados</h2><p>Consulta limitada pela API · detalhes expandíveis</p></div></div>
@for(p of d.itens;track p.id){<article class="panel piap"><div class="section-head"><div><small>PIAP #{{p.id}} · Planta {{p.planta_id}} · {{p.criado_em}}</small><h2>{{p.problema}}</h2></div><cr-badge [label]="p.status"/></div><div class="flags">@if(p.top3){<span class="tag">Top 3</span>}@if(p.go_and_see){<span class="tag">Go & See</span>}@if(p.suporte_solicitado){<span class="tag">Suporte solicitado</span>}</div><div class="facts"><div><small>Impacto</small><p>{{p.impacto}}</p></div><div><small>Ação imediata</small><p>{{p.acao_imediata}}</p></div></div><p class="muted">Autor: {{p.criado_por?.nome || 'Não informado'}} · {{p.criado_por?.cargo || '—'}} @if(p.reuniao_id){ · <a [routerLink]="['/reunioes',p.reuniao_id,'resumo']">Reunião #{{p.reuniao_id}}</a>}</p><details><summary>Comentários ({{p.comentarios?.length || 0}}) e escalonamentos ({{p.escalonamentos?.length || 0}})</summary><h3>Comentários</h3><cr-records [rows]="p.comentarios || []"/><h3>Escalonamentos</h3><cr-records [rows]="p.escalonamentos || []"/></details></article>}}
</cr-state>`})
export class Piaps {api=inject(Api);r=new Resource<Envelope<Piap>>();statuses=['ABERTO','EM_ANALISE','EM_TRATATIVA','CONCLUIDO'];constructor(){this.load()}load(status='',top3=''){this.r.load(()=>this.api.piaps({status,top3}))}}
