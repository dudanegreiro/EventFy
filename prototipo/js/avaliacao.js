'use strict';

/*
 * avaliar.html: avaliação única de uma reserva finalizada (RF17, RN12).
 *
 * O organizador titular escolhe uma nota inteira de 1 a 5, sem comentário, uma
 * única vez. As duas partes da reserva veem a nota depois de registrada. Quem
 * decide se a avaliação é permitida é a API; a tela só mostra o formulário
 * quando ele faz sentido e exibe a mensagem de erro da API quando ela recusa.
 */
(function () {
  const api = window.EventFyApi;
  const dateTime = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

  function byId(id) {
    return document.getElementById(id);
  }

  function reservationIdFromUrl() {
    const value = new URLSearchParams(window.location.search).get('reserva');
    return /^[0-9]+$/.test(value || '') ? value : null;
  }

  function showRating(nota) {
    byId('rating-form').hidden = true;
    byId('rating-info').textContent = `Nota registrada: ${nota} de 5.`;
  }

  async function initialize() {
    const loading = byId('rating-loading');
    const view = byId('rating-view');
    const problem = byId('rating-problem');
    const error = byId('rating-error');

    function showProblem(text) {
      loading.hidden = true;
      view.hidden = true;
      byId('rating-problem-message').textContent = text;
      problem.hidden = false;
    }

    const reservationId = reservationIdFromUrl();
    if (!reservationId) {
      showProblem('Abra esta tela pela lista de reservas.');
      return;
    }
    const session = api.requireSession();
    if (!session) {
      return;
    }

    let reservation;
    let service;
    let rating = null;
    try {
      reservation = await api.apiFetch(`/api/reservas/${reservationId}`);
      service = await api.apiFetch(`/api/servicos/${reservation.id_servico}`, { auth: false });
      try {
        rating = await api.apiFetch(`/api/reservas/${reservationId}/avaliacao`);
      } catch (failure) {
        if (failure.status !== 404) {
          throw failure;
        }
      }
    } catch (failure) {
      showProblem(failure.status === 404
        ? 'Esta reserva não existe ou não está ligada à sua conta.'
        : failure.message);
      return;
    }

    byId('summary-service').textContent = service ? service.nome : `Serviço ${reservation.id_servico}`;
    byId('summary-event').textContent = reservation.nome_evento || `Evento ${reservation.id_evento}`;
    byId('summary-start').textContent = dateTime.format(new Date(reservation.data_inicio));
    byId('summary-end').textContent = dateTime.format(new Date(reservation.data_fim));
    api.showStatus(byId('summary-status'), reservation.status);
    byId('history-link').href = `historico.html?reserva=${encodeURIComponent(reservation.id_reserva)}`;

    const info = byId('rating-info');
    const form = byId('rating-form');
    if (rating) {
      showRating(rating.nota);
    } else if (reservation.status !== 'FINALIZADA') {
      info.textContent = 'A avaliação fica disponível depois que o serviço é prestado e a reserva é finalizada.';
    } else if (session.role === 'ORGANIZADOR') {
      info.textContent = 'O serviço foi prestado. Sua nota ajuda outros organizadores.';
      form.hidden = false;
    } else {
      info.textContent = 'O organizador ainda não avaliou esta reserva.';
    }

    form.addEventListener('submit', async event => {
      event.preventDefault();
      const chosen = form.querySelector('input[name="nota"]:checked');
      if (!chosen) {
        error.textContent = 'Escolha uma nota de 1 a 5.';
        error.hidden = false;
        return;
      }
      const submit = byId('rating-submit');
      submit.disabled = true;
      error.hidden = true;
      try {
        const saved = await api.apiFetch(`/api/reservas/${reservationId}/avaliacao`, {
          method: 'POST',
          body: { nota: Number(chosen.value) }
        });
        showRating(saved.nota);
      } catch (failure) {
        error.textContent = failure.message;
        error.hidden = false;
        submit.disabled = false;
      }
    });

    loading.hidden = true;
    view.hidden = false;
  }

  document.addEventListener('DOMContentLoaded', initialize);
})();
