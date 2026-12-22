'use strict';
const el = id => document.getElementById(id);
const juices = [
 ['Laranja', 'Clássicos', 990, 'left top'],
 ['Maçã e hortelã', 'Misturas', 1290, 'right top'],
 ['Morango e amora', 'Misturas', 1490, 'left bottom'],
 ['Abacaxi', 'Clássicos', 1090, 'right bottom']
];
const quantities = juices.map(()=>0);
const money = n => (n/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
let filter='Todos',timer;
function notify(text){
 clearTimeout(timer);el('toast').textContent=text;
 timer=setTimeout(()=>el('toast').textContent='',2300);
}
function render(){
 let total=0,count=0;
 el('items').replaceChildren();el('grid').replaceChildren();
 juices.forEach(([name,kind,price,position],i)=>{
  const n=quantities[i];
  if(filter==='Todos'||kind===filter){
   const box=document.createElement('article');box.className='product';
   box.innerHTML='<div class="photo"></div><h3>'+name+'</h3><p>300 ml</p><div class="price">'+money(price)+'<button class="plus" aria-label="Adicionar '+name+'">+</button></div>';
   box.firstChild.style.setProperty('--pos',position);
   box.querySelector('button').onclick=()=>{quantities[i]++;render();notify(name+' na sacola');};
   el('grid').append(box);
  }
  if(!n)return;
  total+=price*n;count+=n;
  const row=document.createElement('div');row.className='row';
  row.innerHTML='<div><b>'+name+'</b><br>'+money(n*price)+'</div><div class="step"><button aria-label="Remover '+name+'">−</button>'+n+'<button aria-label="Mais '+name+'">+</button></div>';
  row.querySelectorAll('button').forEach((btn,j)=>btn.onclick=()=>{quantities[i]+=j?1:-1;render()});
  el('items').append(row);
 });
 if(!count)el('items').textContent='Sua sacola está vazia.';
 el('bag').querySelector('b').textContent=count;
 el('finish').disabled=!count;
 el('total').textContent=count?'Total: '+money(total):'';
}
el('filters').onclick=e=>{
 if(!e.target.matches('button'))return;
 filter=e.target.textContent;
 for(const b of el('filters').children)b.setAttribute('aria-pressed',b===e.target);
 render();
};
el('profile').onclick=()=>account.open(account.user?'profile':'login');
el('bag').onclick=()=>el('cart').showModal();
el('close').onclick=()=>el('cart').close();
el('finish').onclick=async()=>{
 if(!await verify()){el('cart').close();account.open('login');return}
 quantities.fill(0);render();el('cart').close();notify('Pedido simulado com sucesso!');
};
function route(){
 const lab=location.hash==='#lab';
 el('store').hidden=lab;el('laboratory').hidden=!lab;
 [...el('tabs').children].forEach((a,i)=>a.classList.toggle('active',Boolean(i)===lab));
 if(location.hash!=='#sabores')window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
window.addEventListener('authchange',e=>{
 el('profile').querySelector('span').textContent=e.detail?.username||'Entrar';
 el('profile').setAttribute('aria-label',e.detail?'Minha conta':'Entrar');
});
function record({title,message,status}){
 const a=document.createElement('article'),b=document.createElement('strong'),p=document.createElement('p');
 b.textContent=(status?'HTTP '+status:'Conexão')+' • '+title;
 b.className=status>=200&&status<300?'ok':'';
 p.textContent=message;
 a.append(b,p);el('events').prepend(a);
 if(el('events').children.length>8)el('events').lastChild.remove();
}
window.addEventListener('labresult',e=>record(e.detail));
async function verify(){
 try{
 const res=await fetch('/auth/me',{cache:'no-store'});
 const data=await res.json();
 const ok=res.ok&&!!data.username;
 record({title:ok?'Perfil autorizado':'Perfil indisponível',message:ok?'A sessão expira em até '+Math.ceil(data.expires_in/60)+' min.':res.status===401?'O servidor exige uma sessão válida.':'Não foi possível validar a sessão.',status:res.status});
 return ok;
 }catch{record({title:'Sem resposta',message:'Confira a conexão com a VM.',status:0});return false}
}
el('check').onclick=verify;
el('clear').onclick=()=>el('events').replaceChildren();
document.querySelectorAll('#laboratory [data-mode]').forEach(b=>b.onclick=()=>account.open(b.dataset.mode));
render();route();
el('examples').onclick=async()=>{
 const out=el('comparison');
 try{
 const response=await fetch('/auth/policy-check');
 if(!response.ok)throw Error();
 const values=await response.json();
 out.replaceChildren();
 for(const {sample,accepted} of values){
 const p=document.createElement('p');
 p.textContent='“'+sample+'” — '+(accepted?'aceita pela política':'rejeitada');
 out.append(p);
 }
 record({title:'Política consultada',message:'Exemplos fictícios validados sem criar contas.',status:response.status});
 }catch{out.textContent='Não foi possível consultar o servidor.'}
};
