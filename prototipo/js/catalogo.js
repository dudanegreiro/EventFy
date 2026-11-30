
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

  const dateTime = new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'short'
  });

  const ICONS = [
    ['som', '🔊'],
    ['ilumin', '💡'],
    ['espaco', '🏛️'],
    ['equipe', '👥'],
    ['aliment', '🍽️'],
    ['buffet', '🍽️']
  ];

  const SEARCH_DELAY_MS = 300;

  function byId(id) {
    return document.getElementById(id);
  }

  function normalize(text) {
    return String(text || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase();
  }

  function iconFor(category) {
    const key = normalize(category);
    const match = ICONS.find(([word]) => key.includes(word));

    return match ? match[1] : '🎉';
  }

  function formatPrice(value) {
    const number = Number(value);

    if (value === null || value === undefined || value === ''
        || !Number.isFinite(number)) {
      return 'Preço a consultar';
    }

    const hasCents = !Number.isInteger(number);

    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
      minimumFractionDigits: hasCents ? 2 : 0,
      maximumFractionDigits: 2
    }).format(number);
  }

  function formatPeriod(period) {
    if (!period || !period.data_inicio || !period.data_fim) {
      return 'Período não informado';
    }

    const start = new Date(period.data_inicio);
    const end = new Date(period.data_fim);

    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
      return 'Período inválido';
    }

    return `${dateTime.format(start)} a ${dateTime.format(end)}`;
  }

  /* ---------- Catálogo ---------- */

  function buildCard(service) {
    const card = document.createElement('article');
    card.className = 'card';

    // Imagem/ícone
    const thumb = document.createElement('div');
    thumb.className = 'thumb';
    thumb.textContent = iconFor(service.categoria);
    card.appendChild(thumb);

    const body = document.createElement('div');
    body.className = 'card-body';

    // Categoria
    const pill = document.createElement('span');
    pill.className = 'pill';
    pill.textContent = service.categoria || 'Sem categoria';
    body.appendChild(pill);

    // Nome
    const title = document.createElement('h2');
    title.textContent = service.nome || 'Serviço sem nome';
    body.appendChild(title);

    // Descrição
    const description = document.createElement('p');
    description.textContent =
      service.descricao || 'Sem descrição informada.';
    body.appendChild(description);

    // Localização
    const place = document.createElement('p');
    place.className = 'muted';
    place.textContent =
      service.localizacao || 'Local não informado';
    body.appendChild(place);

    // Preço
    const price = document.createElement('strong');
    price.textContent = `${formatPrice(service.preco)} / evento`;
    body.appendChild(price);

    // Link para detalhes
    const link = document.createElement('a');
    link.className = 'button small';
    link.href = `servico.html?servico=${encodeURIComponent(service.id_servico)}`;
    link.textContent = 'Ver detalhes';
    body.appendChild(link);

    card.appendChild(body);

    return card;
  }

  /*
   * Lê os campos de filtro.
   * Retorna { query } ou { error } com a mensagem de validação.
   */

  function readFilters() {
    const text = id => {
      const element = byId(id);
      return element ? element.value.trim() : '';
    };

    const minValue = text('price-min');
    const maxValue = text('price-max');

    const minPrice = minValue === '' ? null : Number(minValue);
    const maxPrice = maxValue === '' ? null : Number(maxValue);

    const start = text('date-start');
    const end = text('date-end');

    // Validação dos preços
    if (
      (minPrice !== null &&
        (!Number.isFinite(minPrice) || minPrice < 0)) ||
      (maxPrice !== null &&
        (!Number.isFinite(maxPrice) || maxPrice < 0)) ||
      (minPrice !== null &&
        maxPrice !== null &&
        maxPrice < minPrice)
    ) {
      return {
        error: 'Informe uma faixa de preço válida.'
      };
    }

    // Validação das datas
    if ((start && !end) || (!start && end)) {
      return {
        error: 'Informe um período de disponibilidade válido.'
      };
    }

    if (start && end) {
      const startDate = new Date(`${start}T00:00:00`);
      const endDate = new Date(`${end}T00:00:00`);

      if (
        Number.isNaN(startDate.getTime()) ||
        Number.isNaN(endDate.getTime()) ||
        end < start
      ) {
        return {
          error: 'Informe um período de disponibilidade válido.'
        };
      }
    }

    const categoryElement = byId('category');

    const query = {
      termo: text('search'),
      categoria: categoryElement ? categoryElement.value : '',
      preco_minimo: minPrice,
      preco_maximo: maxPrice,
      localizacao: text('location'),
      limit: 100
    };

    if (start && end) {
      // O servidor exige data e hora com fuso.
      // O período considera o dia inteiro no horário local.
      query.data_inicio =
        new Date(`${start}T00:00:00`).toISOString();

      query.data_fim =
        new Date(`${end}T23:59:59.999`).toISOString();
    }

    return { query };
  }

  function initializeCatalog() {
    const cards = byId('cards');

    // Se não estiver na página do catálogo, não executa.
    if (!cards) {
      return;
    }

    const emptyState = byId('empty-state');
    const filterError = byId('filter-error');
    const catalogError = byId('catalog-error');
    const status = byId('catalog-status');
    const category = byId('category');

    let latestRequest = 0;
    let timer = null;

    function showMessage(element, message) {
      if (!element) {
        return;
      }

      element.textContent = message;
      element.hidden = false;
    }

    function hideMessage(element) {
      if (element) {
        element.hidden = true;
      }
    }

    // Carrega as categorias disponíveis na API.
    async function loadCategories() {
      if (!category) {
        return;
      }

      try {
        const services = await api.apiFetch(
          '/api/servicos',
          {
            auth: false,
            query: { limit: 100 }
          }
        );

        const names = [
          ...new Set(
            services
              .map(service => service.categoria)
              .filter(Boolean)
          )
        ].sort((a, b) => a.localeCompare(b, 'pt-BR'));

        // Evita duplicar opções caso a função seja executada novamente.
        const existing = new Set(
          Array.from(category.options).map(option => option.value)
        );

        names.forEach(name => {
          if (existing.has(name)) {
            return;
          }

          const option = document.createElement('option');
          option.value = name;
          option.textContent = name;

          category.appendChild(option);
        });

      } catch (error) {
        // As categorias são apenas um atalho.
        // A listagem principal continua funcionando.
      }
    }

    // Busca os serviços de acordo com os filtros.
    async function loadServices() {
      const request = ++latestRequest;
      const filters = readFilters();

      hideMessage(filterError);
      hideMessage(catalogError);
      hideMessage(emptyState);

      if (filters.error) {
        cards.replaceChildren();

        if (status) {
          status.hidden = true;
        }

        showMessage(filterError, filters.error);
        return;
      }

      if (status) {
        status.textContent = 'Carregando serviços...';
        status.hidden = false;
      }

      try {
        const services = await api.apiFetch(
          '/api/servicos',
          {
            auth: false,
            query: filters.query
          }
        );

        // Ignora respostas de pesquisas anteriores.
        if (request !== latestRequest) {
          return;
        }

        const validServices = Array.isArray(services)
          ? services
          : [];

        cards.replaceChildren(
          ...validServices.map(buildCard)
        );

        if (status) {
          status.hidden = true;
        }

        if (emptyState) {
          emptyState.hidden = validServices.length > 0;
        }

      } catch (error) {
        if (request !== latestRequest) {
          return;
        }

        cards.replaceChildren();

        if (status) {
          status.hidden = true;
        }

        showMessage(
          catalogError,
          error.message || 'Não foi possível carregar os serviços.'
        );
      }
    }

    // Aguarda um pequeno intervalo antes de pesquisar.
    function scheduleSearch() {
      window.clearTimeout(timer);

      timer = window.setTimeout(
        loadServices,
        SEARCH_DELAY_MS
      );
    }

    // Campos de texto e preço.
    ['search', 'price-min', 'price-max', 'location'].forEach(id => {
      const element = byId(id);

      if (element) {
        element.addEventListener('input', scheduleSearch);
      }
    });

    // Categoria e período.
    ['category', 'date-start', 'date-end'].forEach(id => {
      const element = byId(id);

      if (element) {
        element.addEventListener('change', loadServices);
      }
    });

    loadCategories();
    loadServices();
  }

  /* ---------- Detalhe do serviço ---------- */

  function initializeServiceDetails() {
    const detail = byId('service-detail');

    // Se não estiver na página de detalhes, não executa.
    if (!detail) {
      return;
    }

    const loading = byId('service-loading');
    const notFound = byId('service-not-found');
    const message = byId('service-error-message');

    const serviceId = new URLSearchParams(
      window.location.search
    ).get('servico');

    function showProblem(text) {
      if (loading) {
        loading.hidden = true;
      }

      if (message) {
        message.textContent = text;
      }

      if (notFound) {
        notFound.hidden = false;
      }
    }

    // Validação do ID recebido pela URL.
    if (!/^[0-9]+$/.test(serviceId || '')) {
      showProblem(
        'Volte ao catálogo e escolha um serviço para consultar os detalhes.'
      );

      return;
    }

    // Busca os detalhes na API.
    api.apiFetch(
      `/api/servicos/${serviceId}`,
      { auth: false }
    )
      .then(service => {
        const image = byId('service-image');
        const category = byId('service-category');
        const name = byId('service-name');
        const description = byId('service-description');
        const price = byId('service-price');
        const location = byId('service-location');
        const availability = byId('service-availability');
        const requestLink = byId('request-link');

        if (image) {
          image.textContent = iconFor(service.categoria);
        }

        if (category) {
          category.textContent =
            service.categoria || 'Sem categoria';
        }

        if (name) {
          name.textContent =
            service.nome || 'Serviço sem nome';
        }

        if (description) {
          description.textContent =
            service.descricao || 'Sem descrição informada.';
        }

        if (price) {
          price.textContent = formatPrice(service.preco);
        }

        if (location) {
          location.textContent =
            service.localizacao || 'Local não informado';
        }

        // Disponibilidades
        if (availability) {
          const periods = Array.isArray(service.disponibilidades)
            ? service.disponibilidades
                .slice(0, 3)
                .map(formatPeriod)
            : [];

          availability.textContent = periods.length > 0
            ? periods.join(' · ')
            : 'Nenhum período publicado pelo prestador';
        }

        // Link para solicitar reserva.
        if (requestLink) {
          requestLink.href =
            `reserva.html?servico=${encodeURIComponent(service.id_servico)}`;
        }

        if (loading) {
          loading.hidden = true;
        }

        detail.hidden = false;
      })
      .catch(error => {
        showProblem(
          error.status === 404
            ? 'Este serviço não existe ou foi desativado. Volte ao catálogo e escolha outro.'
            : error.message || 'Não foi possível carregar os detalhes do serviço.'
        );
      });
  }

  /* ---------- Inicialização ---------- */

  document.addEventListener('DOMContentLoaded', () => {
    if (!api || typeof api.apiFetch !== 'function') {
      console.error(
        'EventFyApi não foi carregada. Verifique a ordem dos scripts.'
      );
      return;
    }

    initializeCatalog();
    initializeServiceDetails();
  });

})();
