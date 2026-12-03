'use strict';

/*
 * Interface da sessão: a faixa "Entrar / Sair" do cabeçalho e o formulário
 * da tela de entrada. Depende de api.js, que deve ser carregado antes.
 */
(function () {
  const api = window.EventFyApi;

  function buildSessionBox() {
    const header = document.querySelector('header');
    if (!header) {
      return;
    }

    // Reúne os links existentes e a faixa de sessão em um único bloco à direita.
    const links = document.createElement('div');
    links.className = 'header-links';
    header.querySelectorAll(':scope > a').forEach(link => links.appendChild(link));

    const box = document.createElement('div');
    box.className = 'session-box';
    const session = api.getSession();

    if (session) {
      if (session.role === 'ORGANIZADOR' || session.role === 'PRESTADOR') {
        const reservations = document.createElement('a');
        reservations.href = 'reservas.html';
        reservations.textContent = session.role === 'PRESTADOR' ? 'Solicitações' : 'Minhas reservas';
        links.appendChild(reservations);
      }
      if (session.role === 'ORGANIZADOR') {
        const events = document.createElement('a');
        events.href = 'eventos.html';
        events.textContent = 'Meus eventos';
        links.appendChild(events);
      }

      const who = document.createElement('span');
      who.className = 'session-role';
      who.textContent = api.roleLabel(session.role);
      box.appendChild(who);

      const exit = document.createElement('button');
      exit.type = 'button';
      exit.className = 'session-exit';
      exit.textContent = 'Sair';
      exit.addEventListener('click', async () => {
        exit.disabled = true;
        await api.logout();
        window.location.href = 'entrar.html';
      });
      box.appendChild(exit);
    } else if (!document.getElementById('login-form') && !document.getElementById('signup-form')) {
      const target = encodeURIComponent(api.currentPageTarget());
      const enter = document.createElement('a');
      enter.href = `entrar.html?retorno=${target}`;
      enter.textContent = 'Entrar';
      box.appendChild(enter);

      const signup = document.createElement('a');
      signup.href = `cadastro.html?retorno=${target}`;
      signup.className = 'session-signup';
      signup.textContent = 'Criar conta';
      box.appendChild(signup);
    }

    links.appendChild(box);
    header.appendChild(links);
  }

  /* Leva o parâmetro "retorno" de uma tela de acesso para a outra. */
  function keepReturnInSwitchLink(returnTarget) {
    const link = document.querySelector('.auth-switch a');
    if (link && returnTarget !== 'catalogo.html') {
      link.href = `${link.getAttribute('href')}?retorno=${encodeURIComponent(returnTarget)}`;
    }
  }

  const SIGNUP_ERRORS = {
    EMAIL_ALREADY_REGISTERED: 'Já existe uma conta com este e-mail. Entre com ela ou use outro e-mail.'
  };

  function signupProblem(form) {
    const name = form.elements.nome.value.trim();
    const email = form.elements.email.value.trim();
    const password = form.elements.senha.value;
    if (!name) {
      return ['signup-name', 'Informe o seu nome.'];
    }
    if (!email || !form.elements.email.checkValidity()) {
      return ['signup-email', 'Informe um e-mail válido.'];
    }
    if (password.length < 12) {
      return ['signup-password', 'A senha precisa ter pelo menos 12 caracteres.'];
    }
    if (new TextEncoder().encode(password).length > 72) {
      return ['signup-password', 'A senha está longa demais. Use no máximo 72 caracteres simples.'];
    }
    if (password !== form.elements.confirmacao.value) {
      return ['signup-confirm', 'A confirmação não é igual à senha.'];
    }
    return null;
  }

  function initializeSignupPage() {
    const form = document.getElementById('signup-form');
    if (!form) {
      return;
    }

    const error = document.getElementById('signup-error');
    const submit = document.getElementById('signup-submit');
    const returnTarget = api.safeReturnTarget(
      new URLSearchParams(window.location.search).get('retorno')
    );
    keepReturnInSwitchLink(returnTarget);

    if (api.getSession()) {
      window.location.replace(returnTarget);
      return;
    }

    function showError(message, fieldId) {
      error.textContent = message;
      error.hidden = false;
      if (fieldId) {
        document.getElementById(fieldId).focus();
      }
    }

    form.addEventListener('submit', async event => {
      event.preventDefault();
      error.hidden = true;
      const problem = signupProblem(form);
      if (problem) {
        showError(problem[1], problem[0]);
        return;
      }

      const email = form.elements.email.value.trim();
      const password = form.elements.senha.value;
      submit.disabled = true;
      submit.textContent = 'Criando conta...';
      try {
        await api.apiFetch('/api/auth/register', {
          method: 'POST',
          auth: false,
          body: {
            nome: form.elements.nome.value.trim(),
            email,
            senha: password,
            tipo_usuario: form.elements.tipo_usuario.value
          }
        });
      } catch (failure) {
        showError(
          SIGNUP_ERRORS[failure.code]
            || (failure.status === 422 ? 'Confira os dados informados e tente de novo.' : failure.message),
          failure.code === 'EMAIL_ALREADY_REGISTERED' ? 'signup-email' : null
        );
        submit.disabled = false;
        submit.textContent = 'Criar conta';
        return;
      }

      try {
        await api.login(email, password);
        window.location.href = returnTarget;
      } catch (failure) {
        // A conta foi criada; só a entrada automática falhou.
        window.location.href = `entrar.html?retorno=${encodeURIComponent(returnTarget)}`;
      }
    });
  }

  function initializeLoginPage() {
    const form = document.getElementById('login-form');
    if (!form) {
      return;
    }

    const error = document.getElementById('login-error');
    const submit = document.getElementById('login-submit');
    const returnTarget = api.safeReturnTarget(
      new URLSearchParams(window.location.search).get('retorno')
    );
    keepReturnInSwitchLink(returnTarget);

    if (api.getSession()) {
      window.location.replace(returnTarget);
      return;
    }

    form.addEventListener('submit', async event => {
      event.preventDefault();
      error.hidden = true;
      submit.disabled = true;
      submit.textContent = 'Entrando...';
      try {
        await api.login(
          document.getElementById('login-email').value.trim(),
          document.getElementById('login-password').value
        );
        window.location.href = returnTarget;
      } catch (failure) {
        error.textContent = failure.status === 401
          ? 'E-mail ou senha incorretos.'
          : failure.message;
        error.hidden = false;
        submit.disabled = false;
        submit.textContent = 'Entrar';
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    buildSessionBox();
    initializeLoginPage();
    initializeSignupPage();
  });
})();
