'use strict';

/*
 * Catálogo e detalhe de serviço lidos da API.
 *
 * As consultas são públicas (não exigem login). Os filtros são enviados ao
 * servidor, que faz a busca; a página só valida o formato do que foi digitado
 * e mostra o resultado, os estados de carregamento, de lista vazia e de erro.
 */
(function () {
  const api = window.EventFyApi;
  const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
  const currencyShort = new Intl.NumberFormat('pt-BR', {
    style: 'currency', currency: 'BRL', minimumFractionDigits: 0, maximumFractionDigits: 2
  });
  const dateTime = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
  const ICONS = [
    ['som', '🔊'], ['ilumin', '🔊'], ['espaco', '🏛️'],
    ['equipe', '👥'], ['aliment', '🍽️'], ['buffet', '🍽️'],
    ['decora', '💐'], ['foto', '📷'], ['film', '🎬']
  ];
  const SEARCH_DELAY_MS = 300;
  const PAGE_SIZE = 100;

  function byId(id) {
    return document.getElementById(id);
  }

  function normalize(text) {
    return String(text || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }

  function iconFor(category) {
    const key = normalize(category);
    const match = ICONS.find(([word]) => key.includes(word));
    return match ? match[1] : '🎉';
  }

  function formatPrice(value) {
    const number = Number(value);
    return Number.isFinite(number) ? currency.format(number) : 'Preço a consultar';
  }

  function formatPeriod(period) {
    return `${dateTime.format(new Date(period.data_inicio))} a ${dateTime.format(new Date(period.data_fim))}`;
  }

  /* ---------- Catálogo ---------- */

  /* Preço do cartão sem os centavos quando o valor é inteiro (R$ 2.500). */
  function formatPriceTag(value) {
    const number = Number(value);
    return Number.isFinite(number) ? currencyShort.format(number) : 'A consultar';
  }

  function buildCard(service) {
    const card = document.createElement('article');
    card.className = 'card card-service';

    // Faixa superior: categoria à esquerda e preço em destaque à direita.
    const thumb = document.createElement('div');
    thumb.className = 'thumb';
    const icon = document.createElement('span');
    icon.className = 'thumb-icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.textContent = iconFor(service.categoria);
    thumb.appendChild(icon);

    const pill = document.createElement('span');
    pill.className = 'pill thumb-pill';
    pill.textContent = service.categoria;
    thumb.appendChild(pill);

    const tag = document.createElement('div');
    tag.className = 'price-tag';
    const amount = document.createElement('strong');
    amount.textContent = formatPriceTag(service.preco);
    const unit = document.createElement('small');
    unit.textContent = '/evento';
    tag.append(amount, unit);
    thumb.appendChild(tag);
    card.appendChild(thumb);

    const body = document.createElement('div');
    body.className = 'card-body';

    const title = document.createElement('h2');
    title.textContent = service.nome;
    body.appendChild(title);

    const place = document.createElement('p');
    place.className = 'muted card-place';
    place.textContent = service.localizacao || 'Local não informado';
    body.appendChild(place);

    const description = document.createElement('p');
    description.className = 'card-description';
    description.textContent = service.descricao || 'Sem descrição informada.';
    body.appendChild(description);

    const link = document.createElement('a');
    link.className = 'button small secondary';
    link.href = `servico.html?servico=${encodeURIComponent(service.id_servico)}`;
    link.textContent = 'Ver detalhes';
    body.appendChild(link);

    card.appendChild(body);
    return card;
  }

  /* Lê os campos de filtro; devolve { query } ou { error } com a mensagem de validação. */
  function readFilters() {
    const text = id => byId(id).value.trim();
    const minPrice = text('price-min') === '' ? null : Number(text('price-min'));
    const maxPrice = text('price-max') === '' ? null : Number(text('price-max'));
    const start = text('date-start');
    const end = text('date-end');

    if ((minPrice !== null && (!Number.isFinite(minPrice) || minPrice < 0))
        || (maxPrice !== null && (!Number.isFinite(maxPrice) || maxPrice < 0))
        || (minPrice !== null && maxPrice !== null && maxPrice < minPrice)) {
      return { error: 'Informe uma faixa de preço válida.' };
    }
    if ((start && !end) || (!start && end) || (start && end && end < start)) {
      return { error: 'Informe um período de disponibilidade válido.' };
    }

    const query = {
      termo: text('search'),
      categoria: byId('category').value,
      preco_minimo: minPrice,
      preco_maximo: maxPrice,
      localizacao: text('location'),
      limit: PAGE_SIZE
    };
    if (start && end) {
      // O servidor exige data e hora com fuso; o dia inteiro, no horário local.
      query.data_inicio = new Date(`${start}T00:00:00`).toISOString();
      query.data_fim = new Date(`${end}T23:59:59`).toISOString();
    }
    return { query };
  }

  function initializeCatalog() {
    const cards = byId('cards');
    if (!cards) {
      return;
    }
    const emptyState = byId('empty-state');
    const filterError = byId('filter-error');
    const catalogError = byId('catalog-error');
    const status = byId('catalog-status');
    const category = byId('category');
    const loadMore = byId('load-more');
    let latestRequest = 0;
    let currentOffset = 0;
    let categoryLoadError = '';

    function showMessage(element, message) {
      element.textContent = message;
      element.hidden = false;
    }

    async function loadCategories() {
      try {
        const names = new Set();
        for (let offset = 0; ; offset += PAGE_SIZE) {
          const services = await api.apiFetch('/api/servicos', {
            auth: false,
            query: { limit: PAGE_SIZE, offset }
          });
          services.forEach(service => names.add(service.categoria));
          if (services.length < PAGE_SIZE) {
            break;
          }
        }
        const sortedNames = [...names].sort((a, b) => a.localeCompare(b, 'pt-BR'));
        sortedNames.forEach(name => {
          const option = document.createElement('option');
          option.value = name;
          option.textContent = name;
          category.appendChild(option);
        });
      } catch (error) {
        categoryLoadError = `Não foi possível carregar todas as categorias: ${error.message}`;
      }
    }

    async function loadServices(append = false) {
      const request = ++latestRequest;
      const filters = readFilters();
      filterError.hidden = true;
      catalogError.hidden = true;
      emptyState.hidden = true;
      if (!append) {
        loadMore.hidden = true;
      }
      loadMore.disabled = true;

      if (filters.error) {
        cards.replaceChildren();
        status.hidden = true;
        loadMore.disabled = false;
        showMessage(filterError, filters.error);
        return;
      }

      status.textContent = append ? 'Carregando mais serviços...' : 'Carregando serviços...';
      status.hidden = false;
      try {
        const offset = append ? currentOffset + PAGE_SIZE : 0;
        const services = await api.apiFetch('/api/servicos', {
          auth: false,
          query: { ...filters.query, offset }
        });
        if (request !== latestRequest) {
          return; // chegou uma resposta mais nova; esta já não vale
        }
        if (append) {
          cards.append(...services.map(buildCard));
        } else {
          cards.replaceChildren(...services.map(buildCard));
        }
        currentOffset = offset;
        status.hidden = true;
        emptyState.hidden = cards.children.length > 0;
        loadMore.hidden = services.length < PAGE_SIZE;
        if (categoryLoadError) {
          showMessage(catalogError, categoryLoadError);
        }
      } catch (error) {
        if (request !== latestRequest) {
          return;
        }
        if (!append) {
          cards.replaceChildren();
        }
        status.hidden = true;
        showMessage(catalogError, error.message);
        loadMore.hidden = !append;
      } finally {
        if (request === latestRequest) {
          loadMore.disabled = false;
        }
      }
    }

    let timer = null;
    function scheduleSearch() {
      latestRequest += 1;
      loadMore.hidden = true;
      window.clearTimeout(timer);
      timer = window.setTimeout(loadServices, SEARCH_DELAY_MS);
    }

    ['search', 'price-min', 'price-max', 'location'].forEach(id => {
      byId(id).addEventListener('input', scheduleSearch);
    });
    ['category', 'date-start', 'date-end'].forEach(id => {
      byId(id).addEventListener('change', loadServices);
    });
    loadMore.addEventListener('click', () => loadServices(true));

    // A barra de busca grande é um formulário; Enter ou "Pesquisar" busca sem recarregar a página.
    byId('catalog-search').addEventListener('submit', event => {
      event.preventDefault();
      window.clearTimeout(timer);
      loadServices();
    });

    // A página inicial envia a busca por endereço: catalogo.html?termo=...&de=AAAA-MM-DD&ate=AAAA-MM-DD
    const params = new URLSearchParams(window.location.search);
    const isDay = value => /^\d{4}-\d{2}-\d{2}$/.test(value || '');
    byId('search').value = (params.get('termo') || '').slice(0, 160);
    if (isDay(params.get('de'))) {
      byId('date-start').value = params.get('de');
    }
    if (isDay(params.get('ate'))) {
      byId('date-end').value = params.get('ate');
    }

    loadCategories().then(loadServices);
  }

  /* ---------- Detalhe do serviço ---------- */

  function initializeServiceDetails() {
    const detail = byId('service-detail');
    if (!detail) {
      return;
    }
    const loading = byId('service-loading');
    const notFound = byId('service-not-found');
    const message = byId('service-error-message');
    const serviceId = new URLSearchParams(window.location.search).get('servico');

    function showProblem(text) {
      loading.hidden = true;
      message.textContent = text;
      notFound.hidden = false;
    }

    if (!/^[0-9]+$/.test(serviceId || '')) {
      showProblem('Volte ao catálogo e escolha um serviço para consultar os detalhes.');
      return;
    }

    api.apiFetch(`/api/servicos/${serviceId}`, { auth: false }).then(service => {
      byId('service-image').textContent = iconFor(service.categoria);
      byId('service-category').textContent = service.categoria;
      byId('service-name').textContent = service.nome;
      byId('service-description').textContent = service.descricao || 'Sem descrição informada.';
      byId('service-price').textContent = formatPrice(service.preco);
      byId('service-location').textContent = service.localizacao || 'Local não informado';

      const availability = byId('service-availability');
      const periods = service.disponibilidades.slice(0, 3).map(formatPeriod);
      availability.textContent = periods.length > 0
        ? periods.join(' · ')
        : 'Nenhum período publicado pelo prestador';

      byId('request-link').href = `reserva.html?servico=${encodeURIComponent(service.id_servico)}`;
      loading.hidden = true;
      detail.hidden = false;
    }).catch(error => {
      showProblem(error.status === 404
        ? 'Este serviço não existe ou foi desativado. Volte ao catálogo e escolha outro.'
        : error.message);
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initializeCatalog();
    initializeServiceDetails();
  });
})();
