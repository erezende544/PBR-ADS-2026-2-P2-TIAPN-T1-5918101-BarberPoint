// Barber Point - front-end (JavaScript puro). Conversa com a API em /api.
const SL=[];for(let h=9;h<18;h++){const x=String(h).padStart(2,'0');SL.push(x+':00',x+':30')}
const PIX='pix@barberpoint.com.br',FORMAS=['Pix','Cartão','Dinheiro'];
const E=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const iso=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const fd=i=>new Date(i+'T12:00').toLocaleDateString('pt-BR',{weekday:'short',day:'2-digit',month:'2-digit'});
const R=v=>'R$ '+Number(v).toFixed(2).replace('.',',');
const DAYS=[];for(let i=0;DAYS.length<7;i++){const d=new Date();d.setDate(d.getDate()+i);if(d.getDay())DAYS.push(iso(d))}
const TODAY=iso(new Date()),TOM=iso(new Date(Date.now()+864e5));
const LS={g:k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},s:(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const S={me:null,view:(LS.g('bp_c')||[]).length||(LS.g('bp_w')||[]).length?'g':'home',step:1,force:false,tab:'ag',reg:false,msg:'',done:null,servicos:[],barbeiros:[],ocupados:[],fora:[],fp:{},mine:{},wl:{},agenda:null,bd:DAYS[0],
sel:{s:[],b:null,d:null,t:null,m:'Pix',cash:'',who:''},g:LS.g('bp_g')||{name:'',phone:''}};
const $v=id=>document.getElementById(id).value.trim();
const digits=s=>String(s).replace(/\D/g,'');
const wa=(ph,m)=>`https://wa.me/55${digits(ph)}?text=${encodeURIComponent(m)}`;
const names=a=>a.servicos.map(s=>s.nome).join(' + ');
const past=(d,t)=>{const n=new Date();return d==TODAY&&t<=String(n.getHours()).padStart(2,'0')+':'+String(n.getMinutes()).padStart(2,'0')};
const flash=(m,ok)=>{S.ok=ok;S.msg=m;S.force=true;draw();document.querySelector('.al[role]')?.scrollIntoView({block:'center'})};
async function api(method,url,body){try{const r=await fetch('/api/'+url,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
let d=null;try{d=await r.json()}catch(e){}return{ok:r.ok,status:r.status,d}}catch(e){return{ok:false,status:0,d:{erro:'Sem conexão com o servidor.'}}}}
const A={};
A.set=(k,v)=>{S[k]=v;S.msg='';S.force=true;draw();scrollTo(0,0);refresh()};
A.step=n=>{S.step=n;S.msg='';S.force=true;draw();scrollTo(0,0);refresh()};
A.f=(k,v)=>{S.g[k]=v;LS.s('bp_g',S.g)};
A.cash=v=>{S.sel.cash=v};
A.who=v=>{S.sel.who=v};
A.fp=(c,v)=>{S.fp[c]=v};
A.tg=(k,v)=>{const s=S.sel;if(k=='s')s.s=s.s.includes(v)?s.s.filter(x=>x!=v):[...s.s,v];else{s[k]=v;if(k=='b'||k=='d')s.t=null}S.msg='';S.force=true;draw();if(k=='b'||k=='d')refresh()};
const cashV=()=>{const v=parseFloat(String(S.sel.cash||'').replace(',','.'));return S.sel.m=='Dinheiro'&&v>0?v:null};
const cashTxt=a=>a.forma=='Dinheiro'&&a.troco_para?` · troco para ${R(a.troco_para)} (troco ${R(a.troco_para-a.total)})`:'';
const valid=()=>{const g=S.g;if(!g.name||g.name.trim().length<2)return 'Informe seu nome.';const p=digits(g.phone).length;return p<10||p>11?'Informe um telefone com DDD.':''};
const payload=()=>{const s=S.sel;return{nome:S.g.name.trim(),telefone:digits(S.g.phone),barbeiro_id:s.b,data:s.d,hora:s.t,servicos:s.s,forma:s.m,troco_para:cashV(),atendido:s.who.trim()}};
A.book=async()=>{const e=valid();if(e)return flash(e);const s=S.sel;if(!s.s.length||!s.b||!s.d||!s.t)return flash('Complete todas as etapas.');
const r=await api('POST','agendamentos',payload());if(!r.ok)return flash(r.d.erro);
const l=LS.g('bp_c')||[];l.push(r.d.codigo);LS.s('bp_c',l);S.done=r.d.codigo;S.step=1;S.sel={s:[],b:null,d:null,t:null,m:'Pix',cash:'',who:''};refresh();draw()};
A.wait=async()=>{const e=valid();if(e)return flash(e);if(!S.sel.s.length)return flash('Escolha os serviços antes.');
const r=await api('POST','espera',payload());if(!r.ok)return flash(r.d.erro);const l=LS.g('bp_w')||[];l.push(r.d.id);LS.s('bp_w',l);S.tab='me';S.step=1;await refresh();flash('Você entrou na lista de espera. Se o horário liberar, avisamos aqui e o barbeiro também pode te chamar.',true)};
A.rw=async id=>{await api('DELETE','espera/'+id);LS.s('bp_w',(LS.g('bp_w')||[]).filter(x=>x!=id));delete S.wl[id];refresh();draw()};
A.take=async id=>{const r=await api('POST',`espera/${id}/reservar`);if(!r.ok)return flash(r.d.erro);
if(S.me){await refresh();return flash('Reservado. Código: '+r.d.codigo,true)}
LS.s('bp_w',(LS.g('bp_w')||[]).filter(x=>x!=id));const l=LS.g('bp_c')||[];l.push(r.d.codigo);LS.s('bp_c',l);S.done=r.d.codigo;await refresh();draw()};
A.find=async()=>{const c=$v('cd').toUpperCase();const r=await api('GET','agendamentos/'+c);if(!r.ok)return flash(r.d.erro);const l=LS.g('bp_c')||[];if(!l.includes(c)){l.push(c);LS.s('bp_c',l)}await refresh();draw()};
A.cancel=async c=>{const r=await api('POST',`agendamentos/${c}/cancelar`);if(!r.ok)flash(r.d.erro);await refresh();draw()};
A.act=async(c,x,forma)=>{const r=await api('POST',`agendamentos/${c}/acao`,{acao:x,forma});if(!r.ok)flash(r.d.erro);await refresh();draw()};
A.login=async()=>{const r=await api('POST','login',{email:$v('e'),senha:$v('w')});if(!r.ok)return flash(r.d.erro);S.me=r.d;await refresh();draw()};
A.regis=async()=>{if($v('w')!=$v('w2'))return flash('As senhas não conferem.');const r=await api('POST','cadastro',{shop:$v('sid'),nome:$v('n'),telefone:digits($v('tel')),email:$v('e'),senha:$v('w')});if(!r.ok)return flash(r.d.erro);S.me=r.d;await refresh();draw()};
A.out=async()=>{await api('POST','logout');S.me=null;S.agenda=null;S.view='home';S.force=true;draw()};
const chip=(on,fn,txt,x,cls)=>`<button class="b ${cls||''} ${on?'on':''} ${x?'x':''}" aria-pressed="${!!on}" onclick="${fn}">${txt}</button>`;
const dayTxt=i=>`<small>${new Date(i+'T12:00').toLocaleDateString('pt-BR',{weekday:'short'}).replace('.','')}</small><b>${i.slice(8)}</b>`;
const msg=()=>S.msg?`<div class="al ${S.ok?'':'erro'}" role="${S.ok?'status':'alert'}">${E(S.msg)}</div>`:'';
const ICON={
tesoura:'<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
barba:'<path d="M5 10c0-4 3-6 7-6s7 2 7 6c0 6-3 10-7 10s-7-4-7-10Z"/><path d="M9 14c2 1.3 4 1.3 6 0"/>',
gota:'<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z"/>',
pincel:'<path d="m15 4 5 5-9 9H8l-1 2-3 1 1-3 2-1v-3l8-10Z"/>',
agenda:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
lista:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>'};
const icon=n=>`<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${ICON[n]}</svg>`;
const SERV={'Corte de cabelo':['tesoura','Corte na tesoura ou máquina'],'Barba':['barba','Aparar e modelar'],'Lavagem':['gota','Lavar e secar'],'Tintura':['pincel','Coloração de cabelo ou barba']};
const STATUS={pendente:'Aguardando confirmação',confirmado:'Confirmado','concluído':'Concluído',cancelado:'Cancelado',recusado:'Recusado',faltou:'Faltou'};
const tag=(k,t)=>`<span class="tag" data-s="${k}">${t}</span>`;
const brand=`<button class="brand" onclick="A.set('view','home')"><img src="logo.svg" alt="" width="52" height="38"><span>Barber Point</span></button>`;
const head=(t,p,extra)=>`<div class="head"><div><h1>${t}</h1>${p?`<p>${p}</p>`:''}</div>${extra||''}</div>`;
const nav=(on,fn,ic,txt)=>`<button class="nav ${on?'on':''}" ${on?'aria-current="page"':''} onclick="${fn}">${icon(ic)}<span>${txt}</span></button>`;
const shell=(menu,user,out,content)=>`<div class="shell"><aside>${brand}<nav aria-label="Principal">${menu}</nav><div class="who"><b>${user}</b>${out}</div></aside><main>${content}</main></div>`;

function homeV(){const words='Agende seu corte sem trocar mensagens'.split(' ').map((w,i)=>`<span style="--i:${i}">${w}</span>`).join(' ');
return `<div class="land"><header>${brand}<button class="b" onclick="A.set('view','login')">Entrar como barbeiro</button></header><main class="hero">
<h1 class="words">${words}</h1><p>Escolha serviço, barbeiro, dia e hora. Uma agenda só para clientes e barbeiros, sem dois clientes no mesmo horário.</p>
<div class="ch"><button class="p" onclick="A.set('view','g')">Sou cliente</button><button class="b" onclick="A.set('view','login')">Sou barbeiro</button></div></main></div>`}

function authV(){return `<div class="land"><header>${brand}<button class="b" onclick="A.set('view','home')">Voltar</button></header><main class="auth"><div class="box">
<h1>${S.reg?'Criar conta de barbeiro':'Área do barbeiro'}</h1>${msg()}
${S.reg?'<label for="sid">ID da barbearia</label><input id="sid"><label for="n">Nome</label><input id="n" autocomplete="name"><label for="tel">Telefone com DDD</label><input id="tel" type="tel" autocomplete="tel">':''}<label for="e">E-mail</label><input id="e" type="email" autocomplete="email"><label for="w">Senha</label><input id="w" type="password" autocomplete="${S.reg?'new-password':'current-password'}">${S.reg?'<label for="w2">Confirmar senha</label><input id="w2" type="password" autocomplete="new-password">':''}
<button class="p wide" onclick="${S.reg?'A.regis()':'A.login()'}">${S.reg?'Cadastrar':'Entrar'}</button><button class="b g wide" onclick="A.set('reg',${!S.reg})">${S.reg?'Já tenho conta':'Criar conta'}</button></div></main></div>`}

const PASSOS=[['Serviços','O que vamos fazer?','Pode escolher mais de um serviço.'],['Barbeiro','Quem vai te atender?',''],
['Data e horário','Escolha o dia e a hora',''],['Confirmar','Confirmar agendamento','Revise os dados e escolha como vai pagar.']];
const total=()=>S.sel.s.reduce((a,i)=>a+(S.servicos.find(x=>x.id==i)||{preco:0}).preco,0);
const barb=()=>(S.barbeiros.find(b=>b.id==S.sel.b)||{}).nome||'';
const servNames=()=>S.servicos.filter(x=>S.sel.s.includes(x.id)).map(x=>E(x.nome)).join(', ');

function wizard(){const s=S.sel,g=S.g,n=S.step,[,titulo,sub]=PASSOS[n-1],ocupado=s.t&&S.ocupados.includes(s.t);
let h=head(titulo,n==3?`Barbeiro: ${E(barb())}.`:sub);
h+=`<ol class="steps">${PASSOS.map((p,i)=>`<li class="${i+1<n?'ok':i+1==n?'on':''}" ${i+1==n?'aria-current="step"':''}>${i+1<n?`<button onclick="A.step(${i+1})">${p[0]}</button>`:`<span>${p[0]}</span>`}</li>`).join('')}</ol>${msg()}<div class="body">`;
if(n==1)h+=`<div class="cards">${S.servicos.map(v=>{const [ic,desc]=SERV[v.nome]||['tesoura',''];return chip(s.s.includes(v.id),`A.tg('s',${v.id})`,
`<span class="art a-${ic}">${icon(ic)}</span><i class="check"></i><strong>${E(v.nome)}</strong><small>${desc}</small><em>${R(v.preco)}</em>`,false,'card')}).join('')}</div>`;
if(n==2)h+=`<div class="cards">${S.barbeiros.map(b=>chip(s.b==b.id,`A.tg('b',${b.id})`,`<span class="ava" aria-hidden="true">${E(b.nome.charAt(0))}</span><strong>${E(b.nome)}</strong>`,false,'card person')).join('')}</div>`;
if(n==3){h+=`<div class="dt">${DAYS.map(d=>chip(s.d==d,`A.tg('d','${d}')`,dayTxt(d))).join('')}</div>`;
h+=s.d?`<div class="gr">${SL.map(t=>past(s.d,t)||S.fora.includes(t)?`<button class="b off" disabled>${t}</button>`:chip(s.t==t,`A.tg('t','${t}')`,t+(S.ocupados.includes(t)?'<span class="sr"> ocupado</span>':''),S.ocupados.includes(t))).join('')}</div>
<p class="m">Riscado: ocupado, toque para entrar na lista de espera. Tracejado: indisponível.</p>`:'<p class="m">Escolha um dia para ver os horários.</p>'}
if(n==4)h+=`<div class="two"><dl class="box"><div><dt>Serviços</dt><dd>${servNames()}</dd></div><div><dt>Barbeiro</dt><dd>${E(barb())}</dd></div><div><dt>Quando</dt><dd>${s.d?fd(s.d):''} · ${s.t||''}</dd></div><div><dt>Total</dt><dd>${R(total())}</dd></div></dl>
<div><h2>Forma de pagamento</h2><div class="pay">${FORMAS.map(p=>chip(s.m==p,`A.tg('m','${p}')`,p,false,'radio')).join('')}</div>${s.m=='Dinheiro'?`<label for="troco">Troco para quanto? (deixe em branco se não precisar)</label><input id="troco" type="number" min="0" step="0.01" placeholder="Ex.: 50" value="${E(s.cash)}" oninput="A.cash(this.value)">`:''}
<h2>Seus dados</h2><label for="cn">Nome</label><input id="cn" autocomplete="name" value="${E(g.name)}" oninput="A.f('name',this.value)"><label for="ct">Telefone com DDD</label><input id="ct" autocomplete="tel" type="tel" value="${E(g.phone)}" oninput="A.f('phone',this.value)"><label for="ca">Quem será atendido, se não for você</label><input id="ca" maxlength="60" value="${E(s.who)}" oninput="A.who(this.value)"></div></div>`;
const falta=[!s.s.length,!s.b,!s.d||!s.t,false][n-1];
const resumo=s.s.length?`${s.s.length} ${s.s.length>1?'serviços':'serviço'} · ${R(total())}`:'Nenhum serviço escolhido';
const info=[servNames()||'Escolha ao menos um.',barb()?E(barb()):'Escolha um barbeiro.',s.t?`${fd(s.d)} · ${s.t}${ocupado?' (ocupado: lista de espera)':''}`:'Escolha dia e hora.','O pagamento é feito depois do atendimento.'][n-1];
const acao=n<4?`<button class="p" ${falta?'disabled':''} onclick="A.step(${n+1})">${['Escolher barbeiro','Escolher horário','Continuar'][n-1]}</button>`:ocupado?`<button class="p" onclick="A.wait()">Entrar na lista de espera</button>`:`<button class="p" onclick="A.book()">Confirmar agendamento</button>`;
return h+`</div><div class="bar"><div><b>${resumo}</b><span>${info}</span></div><div class="ch">${n>1?`<button class="b" onclick="A.step(${n-1})">Voltar</button>`:''}${acao}</div></div>`}

function card(a){return `<li class="row"><div class="main"><b>${names(a)}</b><span>${fd(a.data)} · ${a.hora} · ${E(a.barbeiro)}${a.atendido?` · para ${E(a.atendido)}`:''}</span><span>${R(a.total)} · ${a.forma}${cashTxt(a)} · pagamento: ${a.pagamento} · código ${a.codigo}</span>
${a.pagamento=='liberado'&&a.forma=='Pix'?`<span class="pix">Pague via Pix: <b>${PIX}</b></span>`:''}</div>${tag(a.status,STATUS[a.status])}${['pendente','confirmado'].includes(a.status)?`<div class="ch"><button class="b s" onclick="A.cancel('${a.codigo}')">Cancelar</button></div>`:''}</li>`}

function guest(){const mine=Object.values(S.mine).filter(Boolean),wl=Object.values(S.wl).filter(Boolean);let top='';
mine.filter(a=>['pendente','confirmado'].includes(a.status)&&(a.data==TODAY||a.data==TOM)).forEach(a=>top+=`<div class="al">Lembrete: ${a.data==TODAY?'hoje':'amanhã'} às ${a.hora} com ${E(a.barbeiro)} (${names(a)}).</div>`);
wl.filter(w=>w.livre&&!past(w.data,w.hora)).forEach(w=>top+=`<div class="al"><span>Vaga liberada: ${fd(w.data)} às ${w.hora}.</span><button class="p s" onclick="A.take('${w.id}')">Reservar agora</button></div>`);
let h;
if(S.done)h=`<div class="box done"><svg class="visto" viewBox="0 0 52 52" aria-hidden="true"><circle cx="26" cy="26" r="23"/><path d="M15 27l8 8 15-17"/></svg>${head('Agendamento enviado','O barbeiro vai confirmar em breve.')}<p class="code">${S.done}</p><p class="m">Guarde este código para consultar ou cancelar.</p><button class="p" onclick="S.done=null;A.set('tab','me')">Ver meus agendamentos</button></div>`;
else if(S.tab=='ag')h=wizard();
else{h=head('Meus agendamentos','O status muda conforme o barbeiro avança.',`<button class="p" onclick="A.set('tab','ag')">Novo agendamento</button>`)+msg();
h+=`<div class="box find"><label for="cd">Tem um código? Consulte aqui</label><div class="ch"><input id="cd" placeholder="Código de 8 caracteres" maxlength="8"><button class="b" onclick="A.find()">Consultar</button></div></div>`;
h+=mine.length?`<ul class="list">${mine.sort((a,b)=>(b.data+b.hora).localeCompare(a.data+a.hora)).map(card).join('')}</ul>`:'<p class="m">Nenhum agendamento neste aparelho.</p>';
if(wl.length)h+=`<h2>Lista de espera</h2><ul class="list">${wl.map(w=>`<li class="row"><div class="main"><b>${fd(w.data)} · ${w.hora}</b></div><button class="b s" onclick="A.rw('${w.id}')">Remover</button></li>`).join('')}</ul>`}
const at=k=>!S.done&&S.tab==k;
return shell(nav(at('ag'),"S.done=null;A.set('tab','ag')",'agenda','Agendar')+nav(at('me'),"S.done=null;A.set('tab','me')",'lista','Meus agendamentos'),'Cliente',`<button class="b s g" onclick="A.set('view','home')">Sair</button>`,top+h)}

function barber(){const ag=S.agenda||{agendamentos:[],espera:[],ocupados:0,livres:0,resumo:{bruto:0,taxa:0,liquido:0,taxa_percentual:.2}},rs=ag.resumo;
const B=(id,x,t,p)=>`<button class="${p?'p':'b'} s" onclick="A.act('${id}','${x}')">${t}</button>`;
const dia=new Date(S.bd+'T12:00').toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'});
const stat=(v,t,c)=>`<div class="stat ${c||''}"><b>${v}</b><span>${t}</span></div>`;
let h=head(dia.charAt(0).toUpperCase()+dia.slice(1),'Atendimentos do dia.')+msg()+`<div class="dt">${DAYS.map(d=>chip(S.bd==d,`A.set('bd','${d}')`,dayTxt(d))).join('')}</div>
<div class="stats">${stat(ag.ocupados,'atendimentos')}${stat(ag.livres,'horários livres')}${stat(R(rs.bruto),'recebido (bruto)')}${stat(R(rs.taxa),`taxa da barbearia (${Math.round(rs.taxa_percentual*100)}%)`)}${stat(R(rs.liquido),'a receber (líquido)','dest')}</div>`;
h+=ag.agendamentos.length?`<ul class="list">${ag.agendamentos.map(a=>`<li class="row"><time>${a.hora}</time><div class="main"><b>${names(a)}</b><span>${E(a.cliente)}${a.atendido?` · para ${E(a.atendido)}`:''} · ${E(a.telefone)}</span><span>${R(a.total)} · ${a.forma}${cashTxt(a)} · pagamento: ${a.pagamento}</span></div>${tag(a.status,STATUS[a.status])}
<div class="ch">${a.status=='pendente'?B(a.codigo,'recusar','Recusar')+B(a.codigo,'confirmar','Confirmar',1):''}${a.status=='confirmado'?B(a.codigo,'faltou','Faltou')+B(a.codigo,'cancelar','Cancelar')+B(a.codigo,'concluir','Concluir e liberar pagamento',1):''}${a.pagamento=='liberado'?`<select aria-label="Forma usada no pagamento" onchange="A.fp('${a.codigo}',this.value)">${FORMAS.map(p=>`<option ${(S.fp[a.codigo]||a.forma)==p?'selected':''}>${p}</option>`).join('')}</select><button class="p s" onclick="A.act('${a.codigo}','pagar',S.fp['${a.codigo}'])">Registrar pagamento</button>`:''}
${['pendente','confirmado'].includes(a.status)?`<a class="b s" href="${wa(a.telefone,`Olá ${a.cliente}! Lembrando do seu horário na Barber Point: ${fd(a.data)} às ${a.hora}.`)}" target="_blank" rel="noopener">Lembrar no WhatsApp</a>`:''}</div></li>`).join('')}</ul>`:'<p class="m">Sem agendamentos neste dia.</p>';
if(ag.espera.length)h+=`<h2>Lista de espera</h2><ul class="list">${ag.espera.map(w=>`<li class="row"><time>${w.hora}</time><div class="main"><b>${names(w)}</b><span>${E(w.cliente)} · ${E(w.telefone)}</span></div>${tag(w.livre?'vaga livre':'ocupado',w.livre?'Vaga livre':'Ocupado')}
<div class="ch">${w.livre?`<button class="p s" onclick="A.take('${w.id}')">Reservar para ele(a)</button>`:''}<a class="b s" href="${wa(w.telefone,`Olá ${w.cliente}! Vagou o horário de ${fd(w.data)} às ${w.hora} na Barber Point. Quer confirmar?`)}" target="_blank" rel="noopener">Chamar no WhatsApp</a></div></li>`).join('')}</ul>`;
return shell(nav(true,"A.set('tab','ag')",'agenda','Agenda'),E(S.me.nome),`<button class="b s g" onclick="A.out()">Sair</button>`,h)}

// Só troca o HTML quando muda: a atualização de 5 s não tira o foco nem repete as animações.
let ultimo='',tela='',numeros=[];
const calmo=matchMedia('(prefers-reduced-motion: reduce)');
// Conta do valor anterior até o novo, só nos números do barbeiro que mudaram.
function contar(el,de,texto){const num=t=>parseFloat(String(t).replace(/[^\d,]/g,'').replace(',','.'))||0,a=num(de),b=num(texto),ini=performance.now();
if(a==b||calmo.matches)return;
const passo=agora=>{const p=Math.max(0,Math.min(1,(agora-ini)/600)),v=a+(b-a)*(1-(1-p)**3);el.textContent=p==1?texto:texto.startsWith('R$')?R(v):Math.round(v);if(p<1)requestAnimationFrame(passo)};
requestAnimationFrame(passo)}
// Um toque encerra a entrada, para o redesenho seguinte não animar de novo.
addEventListener('click',()=>document.getElementById('app').classList.remove('in'),true);
function draw(){const app=document.getElementById('app'),at=document.activeElement;
if(/INPUT|SELECT/.test(at.tagName)&&!S.force)return;S.force=false;
const h=S.me?barber():S.view=='home'?homeV():S.view=='login'?authV():guest();
if(h==ultimo)return;ultimo=h;
const foco=at.getAttribute('onclick'),campos=[...app.querySelectorAll('input[id]')].map(i=>[i.id,i.value]);
const chave=[!!S.me,S.view,S.tab,S.step,!!S.done,S.reg].join();
app.innerHTML=h;
app.querySelectorAll('.cards,.gr').forEach(g=>[...g.children].forEach((e,i)=>e.style.setProperty('--i',i)));
const novos=[...app.querySelectorAll('.stat b')];
const finais=novos.map(e=>e.textContent);
novos.forEach((e,i)=>contar(e,numeros[i]||'0',finais[i]));
numeros=finais;
for(const [id,v] of campos){const i=document.getElementById(id);if(i&&!i.hasAttribute('value'))i.value=v}
if(foco){const el=[...app.querySelectorAll('[onclick]')].find(e=>e.getAttribute('onclick')==foco);if(el)el.focus({preventScroll:true})}
if(chave!=tela){tela=chave;app.classList.remove('in');void app.offsetWidth;app.classList.add('in');clearTimeout(draw.t);draw.t=setTimeout(()=>app.classList.remove('in'),900)}}
// Brilho que acompanha o ponteiro nos cartões.
addEventListener('pointermove',e=>{const c=e.target.closest&&e.target.closest('.card');if(!c)return;const r=c.getBoundingClientRect();c.style.setProperty('--mx',e.clientX-r.left+'px');c.style.setProperty('--my',e.clientY-r.top+'px')});
for(const k of ['book','wait','rw','take','find','cancel','act','login','regis','out']){const f=A[k];A[k]=(...a)=>{S.msg='';return f(...a)}}

async function refresh(){if(S.me){const r=await api('GET','agenda?data='+S.bd);if(r.ok)S.agenda=r.d;else if(r.status==401){S.me=null}}
else{const s=S.sel;if(s.b&&s.d){const r=await api('GET',`horarios?barbeiro=${s.b}&data=${s.d}`);if(r.ok){S.ocupados=r.d.ocupados;S.fora=r.d.fora}}
for(const c of LS.g('bp_c')||[]){const r=await api('GET','agendamentos/'+c);S.mine[c]=r.ok?r.d:null}
for(const c of LS.g('bp_w')||[]){const r=await api('GET','espera/'+c);S.wl[c]=r.ok?r.d:null}}draw()}
(async()=>{S.servicos=(await api('GET','servicos')).d||[];S.barbeiros=(await api('GET','barbeiros')).d||[];
const m=await api('GET','me');if(m.ok&&m.d)S.me=m.d;await refresh();setInterval(refresh,5000)})();
