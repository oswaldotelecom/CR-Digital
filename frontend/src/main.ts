import { bootstrapApplication } from '@angular/platform-browser';
import { Component, inject, signal, provideZonelessChangeDetection, ChangeDetectionStrategy } from '@angular/core';
import { provideHttpClient, withXhr } from '@angular/common/http';
import { provideRouter, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { Api } from './app/api';
@Component({selector:'cr-root',standalone:true,imports:[RouterLink,RouterLinkActive,RouterOutlet],changeDetection: ChangeDetectionStrategy.Eager,
template:`
 <a class="skip" href="#main">Ir para conteúdo</a>
 <aside [class.open]="menu()"><div class="brand"><span class="brand-mark">CR</span><div><strong>CR Digital</strong><small>EXCELÊNCIA OPERACIONAL</small></div></div>
 <div class="nav-caption">GESTÃO INDUSTRIAL</div>
 <nav aria-label="Menu principal">
 @for(link of links;track link.path){<a [routerLink]="link.path" routerLinkActive="active" (click)="menu.set(false)"><span class="nav-icon">{{link.icon}}</span>{{link.label}}</a>}
 </nav><div class="sidebar-foot"><span>CR DIGITAL</span><small>Ambiente de consulta</small></div></aside>
 <div class="workspace"><header><button class="menu-toggle" aria-label="Alternar menu" [attr.aria-expanded]="menu()" (click)="menu.set(!menu())">☰</button><div class="breadcrumb">Operação industrial <span>/</span> Central de rotinas</div><div class="health"><i [class.up]="health()==='Disponível'"></i>{{health()}}</div></header><main id="main"><router-outlet/></main><footer>CR Digital · Gestão de rotinas industriais <span>Somente consulta</span></footer></div>
 `})
class App { menu=signal(false); health=signal('Verificando serviço'); links=[{path:'/dashboard',label:'Visão operacional',icon:'▥'},{path:'/reunioes',label:'Reuniões',icon:'▤'},{path:'/piaps',label:'PIAPS',icon:'◉'},{path:'/escalonamentos',label:'Escalonamentos',icon:'⇧'}]; constructor(){inject(Api).health().subscribe({next:x=>this.health.set(x.status==='ok'?'Disponível':'Indisponível'),error:()=>this.health.set('Indisponível')})}}
bootstrapApplication(App,{providers:[provideZonelessChangeDetection(),provideHttpClient(withXhr()),provideRouter([
 {path:'',pathMatch:'full',redirectTo:'dashboard'},
 {path:'dashboard',loadComponent:()=>import('./app/dashboard').then(m=>m.Dashboard)},
 {path:'reunioes',loadComponent:()=>import('./app/meetings').then(m=>m.Meetings)},
 {path:'reunioes/:id/resumo',loadComponent:()=>import('./app/summary').then(m=>m.SummaryPage)},
 {path:'piaps',loadComponent:()=>import('./app/piaps').then(m=>m.Piaps)},
 {path:'escalonamentos',loadComponent:()=>import('./app/escalations').then(m=>m.Escalations)},
 {path:'**',redirectTo:'dashboard'}
])]});
