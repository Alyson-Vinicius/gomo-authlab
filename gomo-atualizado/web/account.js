(() => {
  'use strict';
  const dialog = document.createElement('dialog');
  dialog.id = 'gomo-account';
  dialog.setAttribute('aria-labelledby', 'gomo-title');
  document.body.append(dialog);
  const $ = selector => dialog.querySelector(selector);
  const emit = (name, detail) => window.dispatchEvent(new CustomEvent(name, {detail}));
  const report = (title, message, status) => emit('labresult', {title, message, status});
  let current = null, active = '', busy = false, generation = 0, timer;
  const account = window.account = {open, get user() { return current; }};

  async function api(path, payload) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      const res = await fetch('/auth/' + path, {
        method: payload ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
        headers: payload ? {'Content-Type':'application/json'} : {},
        body: payload ? JSON.stringify(payload) : undefined, signal:controller.signal
      });
      const data = await res.json().catch(() => ({}));
      return {status:res.status, ok:res.ok, data, retry:Number(res.headers.get('Retry-After'))};
    } catch {
      return {status:0, ok:false, data:{}};
    } finally { clearTimeout(timeout); }
  }

  function update(user) {
    generation++;
    clearTimeout(timer);
    current = user;
    if (user && Number.isFinite(user.expires_in)) {
      timer = setTimeout(checkSession, Math.max(1000, (user.expires_in + 1) * 1000));
    }
    emit('authchange', current);
  }

  async function checkSession() {
    const id = generation;
    const response = await api('me');
    if (generation !== id || busy) return;
    if (response.ok && response.data.username) update(response.data);
    else if (response.status === 401 || response.status === 403) {
      const expired = !!current;
      update(null);
      if (expired && dialog.open && active === 'profile') {
        open('login');
        warn('Sua sessão terminou. Entre novamente.');
      }
    } else if (current) timer = setTimeout(checkSession, 30000);
    else update(null);
  }

  const copy = {
    login:['Entrar na Gomo','Acesse sua conta com seu nome de usuário.'],
    register:['Criar conta','Use dados fictícios para explorar a loja.'],
    recover:['Recuperar conta','Use o código que você guardou ao criar a conta ou na última recuperação.'],
    profile:['Minha conta','Você está conectado à Gomo.'],
    saved:['Guarde seu código','Este código recupera sua conta. Guarde-o em um local privado. Ele só aparece uma vez e vale para uma recuperação.']
  };
  const link = (mode, text) => '<button class="ga-link" type="button" data-mode="'+mode+'">'+text+'</button>';
  const button = label => '<button type="submit" class="ga-primary">'+label+'</button>';
  const eye = '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M2 12C6 3 18 3 22 12C18 21 6 21 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';

  function open(mode='login') {
    if (busy || !['login','register','recover','profile'].includes(mode)) return;
    if (mode === 'profile' && !current) mode='login';
    render(mode);
  }
  function render(mode, code='', username='') {
    active=mode;
    const [title, subtitle]=copy[mode];
    let html = '';
    if (mode === 'profile') {
      html = '<dl><dt>Usuário</dt><dd id="ga-user"></dd><dt>E-mail</dt><dd id="ga-email"></dd></dl>' +
        '<button type="button" class="ga-primary" data-close>Continuar comprando</button>' +
        '<button type="submit" class="ga-exit">Sair da conta</button>';
    } else if (mode === 'saved') {
      html = '<label for="ga-code">Código de recuperação</label><textarea hidden id="ga-code" rows="2" readonly spellcheck="false"></textarea>' +
        '<button type="button" class="ga-link" id="ga-reveal">Mostrar código</button> <button type="button" id="ga-copy" class="ga-link">Copiar código</button>' +
        '<label class="ga-ack"><input type="checkbox" required>Já guardei o código em local seguro.</label>' + button('Ir para o login');
    } else {
      const login = mode === 'login';
      html = '<label for="ga-username">Usuário</label><input required name="username" id="ga-username" autocapitalize="none" autocomplete="username" spellcheck="false" minlength="3" maxlength="50" pattern="[A-Za-z0-9._\\-]{3,50}" title="Use de 3 a 50 letras sem acento, números, pontos, traços ou sublinhados.">';
      if (mode==='register') html += '<small>De 3 a 50 caracteres, sem espaços ou acentos.</small><label for="ga-mail">E-mail</label><input required id="ga-mail" name="email" type="email" maxlength="255" autocomplete="email" placeholder="voce@exemplo.com">';
      if (mode==='recover') html += '<label for="ga-recover">Código de recuperação</label><input required id="ga-recover" name="code" type="password" autocomplete="off" maxlength="128">';
      html += '<label for="ga-pass">'+(mode==='recover'?'Nova senha':'Senha')+'</label><div class="ga-secret"><input id="ga-pass" name="password" type="password" required maxlength="128" autocomplete="'+(login?'current-password':'new-password')+'" '+(login?'':'minlength="15" aria-describedby="ga-help"')+'><button type="button" id="ga-eye" aria-label="Mostrar senha" aria-pressed="false">'+eye+'</button></div>';
      html += login ? '<div class="ga-right">'+link('recover','Esqueci minha senha')+'</div>' : '<small id="ga-help">Use de 15 a 128 caracteres, com pelo menos 4 diferentes. Evite senhas comuns.</small>';
      html += button(login?'Entrar':mode==='register'?'Criar conta':'Redefinir senha');
      html += '<div class="ga-bottom">'+(login?'Ainda não tem conta? '+link('register','Criar conta'):link('login','Voltar ao login'))+'</div>';
    }
    dialog.innerHTML='<div class="ga-wrap"><button type="button" class="ga-close" aria-label="Fechar" data-close>×</button><div class="ga-mark">gomo<span>.</span></div><h2 id="gomo-title" tabindex="-1"></h2><p id="ga-intro"></p><form><div id="ga-feedback" role="alert" hidden></div>'+html+'</form></div>';
    $('#gomo-title').textContent=title;
    $('#ga-intro').textContent=subtitle;
    if (current && mode==='profile') {
      $('#ga-user').textContent=current.username;
      $('#ga-email').textContent=current.email;
    }
    if (mode==='saved') $('#ga-code').value=code;
    if ($('#ga-username')) $('#ga-username').value=username;
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop=0;
    $(username?'#ga-pass':$('#ga-username')?'#ga-username':'#gomo-title').focus({preventScroll:true});
  }

  function warn(text) {
    const note=$('#ga-feedback');
    note.textContent=text;
    note.hidden=false;
    dialog.scrollTop=0;
  }
  function close() {
    if (busy || (active==='saved' && !$('input[type=checkbox]').checked && !confirm('Fechar sem guardar o código? Você precisará dele para recuperar a conta.'))) return;
    dialog.close();
    dialog.replaceChildren();
    active='';
  }
  dialog.addEventListener('cancel', event => {event.preventDefault();close();});
  dialog.addEventListener('click', async event => {
    if (busy) return;
    const el=event.target.closest('button');
    if (!el) {
      if(event.target===dialog && active!=='saved') close();
      return;
    }
    if(el.hasAttribute('data-close')) return close();
    if(el.dataset.mode) return open(el.dataset.mode);
    if(el.id==='ga-eye') {
      const show=$('#ga-pass').type==='password';
      $('#ga-pass').type=show?'text':'password';
      el.setAttribute('aria-label',show?'Ocultar senha':'Mostrar senha');
      el.setAttribute('aria-pressed',String(show));
    }
    if(el.id==="ga-reveal"){const field=$("#ga-code");field.hidden=!field.hidden;el.textContent=field.hidden?"Mostrar código":"Ocultar código";}
    if(el.id==='ga-copy') {
      const field=$('#ga-code');
      field.focus();field.select();
      try {
        if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(field.value);
        else throw Error();
        el.textContent='Código copiado';
      } catch {el.textContent='Use Mostrar código e copie manualmente.';}
    }
  });
  let lastUser='';
  dialog.addEventListener('submit', async event => {
    event.preventDefault();
    if (busy) return;
    if(active==='saved') return render('login','',lastUser);
    const payload=Object.fromEntries(new FormData(event.target));
    if (payload.code) payload.code=payload.code.trim();
    const route=active==='profile'?'logout':active;
    const submit=$('button[type=submit]');
    const original=submit.textContent;
    submit.disabled=busy=true;
    submit.textContent='Aguarde…';
    $('#ga-feedback').hidden=true;
    generation++;
    const response=await api(route,payload);
    const me=response.ok && route==='login' ? await api('me') : null;
    submit.disabled=busy=false;
    submit.textContent=original;
    const {status,data,retry}=response;
    if(!response.ok) {
      if(route==='logout' && status===401) {update(null);close();report('Sessão encerrada','A sessão já estava inativa.',status);return;}
      let message='Não foi possível concluir. Tente novamente.';
      if (!status) message='Sem resposta do servidor. Verifique a conexão.';
      else if(status===429) message='Limite de tentativas atingido. Tente novamente '+(retry>0?'em '+Math.ceil(retry/60)+' min.':'mais tarde.');
      else if(status===422 && typeof data.detail==='string') message=data.detail;
      else if(status===400 || status===409 || status===401) {
        message=route==='login'?'Usuário ou senha inválidos.':route==='recover'?'Confira o usuário, o código e a nova senha.':'Confira o usuário, o e-mail e a senha. Use dados disponíveis e evite senhas previsíveis.';
      }
      warn(message);
      report(status===429?'Limite de tentativas':'Solicitação não concluída',message,status);
      return;
    }
    if(route==='login') {
      if(!me.ok || !me.data.username) {
        update(null);
        warn('Não foi possível confirmar a sessão. Confira os cookies do navegador.');
        report('Sessão não confirmada','O perfil não ficou disponível.',me.status);
        return;
      }
      update(me.data);
      render('profile');
      report('Login confirmado','O servidor autorizou o acesso ao perfil.',status);
    } else if(route==='logout') {
      update(null);close();
      report('Logout concluído','O servidor encerrou a sessão.',status);
    } else {
      if(route==='recover') update(null);
      lastUser=payload.username;
      if(!data.recovery_code) return warn('O servidor não retornou o código. Consulte o responsável pelo laboratório.');
      render('saved',data.recovery_code);
      report(route==='recover'?'Senha redefinida':'Conta criada',route==='recover'?'O código anterior e as sessões foram invalidados.':'Cadastro aceito pelo servidor.',status);
    }
  });
  document.addEventListener('visibilitychange',()=>{ if(!document.hidden && !busy) checkSession(); });
  checkSession();
})();
