'use strict';

(function () {
  const api = window.EventFyApi;
  const dateTime = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

  function byId(id) {
    return document.getElementById(id);
  }

  function showMessage(element, text) {
    element.textContent = text;
    element.hidden = false;
  }

  function toLocalInput(value) {
    const date = new Date(value);
    return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 19);
  }

  function toIso(value) {
    return new Date(value).toISOString();
  }

  function initialize() {
    const form = byId('event-form');
    const list = byId('events-list');
    const empty = byId('events-empty');
    const loading = byId('events-loading');
    const pageError = byId('events-error');
    const formError = byId('event-form-error');
    const submit = byId('event-submit');
    let editingId = null;
    let originalEvent = null;

    const session = api.requireSession(['ORGANIZADOR']);
    if (!session) {
      return;
    }
    if (session.forbidden) {
      loading.hidden = true;
      showMessage(pageError, 'Somente organizadores podem gerenciar eventos.');
      byId('new-event').disabled = true;
      return;
    }

    function closeForm() {
      form.reset();
      form.hidden = true;
      formError.hidden = true;
      editingId = null;
      originalEvent = null;
    }

    function openForm(event) {
      editingId = event ? event.id_evento : null;
      originalEvent = event ? {
        nome: event.nome,
        data_inicio: toLocalInput(event.data_inicio),
        data_fim: toLocalInput(event.data_fim),
        local: event.local,
        descricao: event.descricao || ''
      } : null;
      byId('event-form-title').textContent = event ? 'Editar evento' : 'Novo evento';
      submit.textContent = event ? 'Salvar alterações' : 'Salvar evento';
      byId('event-name').value = event ? event.nome : '';
      byId('event-start').value = event ? toLocalInput(event.data_inicio) : '';
      byId('event-end').value = event ? toLocalInput(event.data_fim) : '';
      byId('event-location').value = event ? event.local : '';
      byId('event-description').value = event ? event.descricao || '' : '';
      formError.hidden = true;
      form.hidden = false;
      form.scrollIntoView({ behavior: 'smooth', block: 'start' });
      byId('event-name').focus();
    }

    function buildEventItem(event) {
      const item = document.createElement('li');
      item.className = 'history-entry';

      const title = document.createElement('h2');
      title.textContent = event.nome;
      item.appendChild(title);

      const details = document.createElement('p');
      const start = dateTime.format(new Date(event.data_inicio));
      const end = dateTime.format(new Date(event.data_fim));
      details.textContent = `${start} a ${end} · ${event.local}`;
      item.appendChild(details);

      if (event.descricao) {
        const description = document.createElement('p');
        description.textContent = event.descricao;
        item.appendChild(description);
      }

      const actions = document.createElement('div');
      actions.className = 'flow-actions';
      const edit = document.createElement('button');
      edit.className = 'button secondary';
      edit.type = 'button';
      edit.textContent = 'Editar';
      edit.addEventListener('click', () => openForm(event));
      actions.appendChild(edit);

      const deactivate = document.createElement('button');
      deactivate.className = 'button secondary';
      deactivate.type = 'button';
      deactivate.textContent = 'Excluir';
      deactivate.addEventListener('click', async () => {
        if (!window.confirm(`Deseja excluir o evento “${event.nome}”?`)) {
          return;
        }
        deactivate.disabled = true;
        pageError.hidden = true;
        try {
          await api.apiFetch(`/api/eventos/${event.id_evento}`, { method: 'DELETE' });
          await loadEvents();
        } catch (failure) {
          showMessage(pageError, failure.message);
          deactivate.disabled = false;
        }
      });
      actions.appendChild(deactivate);
      item.appendChild(actions);
      return item;
    }

    async function loadEvents() {
      loading.hidden = false;
      pageError.hidden = true;
      empty.hidden = true;
      list.replaceChildren();
      try {
        const events = await api.apiFetch('/api/eventos');
        loading.hidden = true;
        events.forEach(event => list.appendChild(buildEventItem(event)));
        empty.hidden = events.length !== 0;
      } catch (failure) {
        loading.hidden = true;
        showMessage(pageError, failure.message);
      }
    }

    byId('new-event').addEventListener('click', () => openForm(null));
    byId('event-cancel').addEventListener('click', closeForm);
    form.addEventListener('submit', async submitEvent => {
      submitEvent.preventDefault();
      formError.hidden = true;
      const start = byId('event-start').value;
      const end = byId('event-end').value;
      if (start > end) {
        showMessage(formError, 'O fim do evento deve ser igual ou posterior ao início.');
        return;
      }

      const current = {
        nome: byId('event-name').value.trim(),
        data_inicio: start,
        data_fim: end,
        local: byId('event-location').value.trim(),
        descricao: byId('event-description').value.trim()
      };
      const body = editingId
        ? Object.fromEntries(Object.entries(current)
          .filter(([field, value]) => value !== originalEvent[field])
          .map(([field, value]) => [
            field,
            field === 'data_inicio' || field === 'data_fim' ? toIso(value)
              : field === 'descricao' ? value || null
                : value
          ]))
        : {
          ...current,
          data_inicio: toIso(current.data_inicio),
          data_fim: toIso(current.data_fim),
          descricao: current.descricao || null
        };
      if (editingId && Object.keys(body).length === 0) {
        showMessage(formError, 'Nenhuma alteração para salvar.');
        return;
      }
      submit.disabled = true;
      try {
        await api.apiFetch(
          editingId ? `/api/eventos/${editingId}` : '/api/eventos',
          { method: editingId ? 'PATCH' : 'POST', body }
        );
        closeForm();
        await loadEvents();
      } catch (failure) {
        showMessage(formError, failure.message);
      } finally {
        submit.disabled = false;
      }
    });

    loadEvents();
  }

  document.addEventListener('DOMContentLoaded', initialize);
})();
