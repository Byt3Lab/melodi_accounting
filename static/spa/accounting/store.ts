// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_accounting';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) return res.data;
  return res;
}

function extractError(err: any, fallback: string): string {
  return err?.data?.error?.message || err?.response?.error?.message || err?.message || fallback;
}

export const store = new MelodiStore({
  state: {
    activeTab: 'entries', // entries | accounts | journals | balance
    stats: {
      accounts: 0,
      journals: 0,
      entries: 0,
      posted_entries: 0,
      draft_entries: 0,
      posted_volume: 0,
    },
    accounts: [] as any[],
    journals: [] as any[],
    entries: [] as any[],
    totalEntries: 0,
    entriesPage: 1,
    entriesPerPage: 20,
    trialBalance: { rows: [] as any[], total_debit: 0, total_credit: 0, is_balanced: true },
    search: '',
    journalFilter: '',
    statusFilter: '',
    sourceFilter: '',
    loading: false,
    saving: false,
    seeding: false,
    error: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['entries', 'accounts', 'journals', 'balance'].includes(tab) ? tab : 'entries';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        accounts: Number(stats?.accounts || 0),
        journals: Number(stats?.journals || 0),
        entries: Number(stats?.entries || 0),
        posted_entries: Number(stats?.posted_entries || 0),
        draft_entries: Number(stats?.draft_entries || 0),
        posted_volume: Number(stats?.posted_volume || 0),
      };
    },
    SET_ACCOUNTS(state, items: any[]) {
      state.accounts = Array.isArray(items) ? items : [];
    },
    SET_JOURNALS(state, items: any[]) {
      state.journals = Array.isArray(items) ? items : [];
    },
    SET_ENTRIES(state, { items, total }: { items: any[]; total: number }) {
      state.entries = Array.isArray(items) ? items : [];
      state.totalEntries = Number(total ?? state.entries.length);
    },
    SET_ENTRIES_PAGE(state, page: number) {
      state.entriesPage = Math.max(1, Number(page) || 1);
    },
    SET_ENTRIES_PER_PAGE(state, perPage: number) {
      state.entriesPerPage = Math.max(1, Number(perPage) || 20);
      state.entriesPage = 1;
    },
    SET_TRIAL_BALANCE(state, tb: any) {
      state.trialBalance = {
        rows: Array.isArray(tb?.rows) ? tb.rows : [],
        total_debit: Number(tb?.total_debit || 0),
        total_credit: Number(tb?.total_credit || 0),
        is_balanced: Boolean(tb?.is_balanced ?? true),
      };
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
      state.entriesPage = 1;
    },
    SET_JOURNAL_FILTER(state, val: string) {
      state.journalFilter = val || '';
      state.entriesPage = 1;
    },
    SET_STATUS_FILTER(state, val: string) {
      state.statusFilter = val || '';
      state.entriesPage = 1;
    },
    SET_SOURCE_FILTER(state, val: string) {
      state.sourceFilter = val || '';
      state.entriesPage = 1;
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_SEEDING(state, flag: boolean) {
      state.seeding = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
  },

  actions: {
    async fetchAll({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const limit = state.entriesPerPage || 20;
        const offset = Math.max(0, ((state.entriesPage || 1) - 1) * limit);
        const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (state.search.trim()) params.set('search', state.search.trim());
        if (state.journalFilter) params.set('journal_id', state.journalFilter);
        if (state.statusFilter) params.set('status', state.statusFilter);
        if (state.sourceFilter.trim()) params.set('source_module', state.sourceFilter.trim());

        const srcQs = state.sourceFilter.trim()
          ? `?source_module=${encodeURIComponent(state.sourceFilter.trim())}`
          : '';

        const [statsRes, accRes, jourRes, entRes, tbRes] = await Promise.all([
          api.get(`${API_BASE}/stats${srcQs}`, { notifyOnError: false }),
          api.get(`${API_BASE}/accounts`, { notifyOnError: false }),
          api.get(`${API_BASE}/journals`, { notifyOnError: false }),
          api.get(`${API_BASE}/entries?${params.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/trial-balance${srcQs}`, { notifyOnError: false }),
        ]);

        commit('SET_STATS', unwrapData(statsRes, {}));
        commit('SET_ACCOUNTS', unwrapData(accRes, []));
        commit('SET_JOURNALS', unwrapData(jourRes, []));
        const entItems = unwrapData(entRes, []);
        commit('SET_ENTRIES', { items: entItems, total: entRes?.meta?.total ?? entItems.length });
        commit('SET_TRIAL_BALANCE', unwrapData(tbRes, {}));
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement de la comptabilité.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async fetchEntries({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const limit = state.entriesPerPage || 20;
        const offset = Math.max(0, ((state.entriesPage || 1) - 1) * limit);
        const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (state.search.trim()) params.set('search', state.search.trim());
        if (state.journalFilter) params.set('journal_id', state.journalFilter);
        if (state.statusFilter) params.set('status', state.statusFilter);
        if (state.sourceFilter.trim()) params.set('source_module', state.sourceFilter.trim());
        const entRes = await api.get(`${API_BASE}/entries?${params.toString()}`, { notifyOnError: false });
        const entItems = unwrapData(entRes, []);
        commit('SET_ENTRIES', { items: entItems, total: entRes?.meta?.total ?? entItems.length });
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des écritures.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async createEntry({ commit, dispatch }: any, { payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/entries`, payload, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async postEntry({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/entries/post`, { entry_id: id }, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Validation impossible.'));
        return false;
      }
    },

    async reverseEntry({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/entries/reverse`, { entry_id: id }, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Contrepassation impossible.'));
        return false;
      }
    },

    async deleteEntry({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/entries/${encodeURIComponent(id)}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async createAccount({ commit, dispatch }: any, { payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/accounts`, payload, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Création du compte impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteAccount({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/accounts/${encodeURIComponent(id)}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async createJournal({ commit, dispatch }: any, { payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/journals`, payload, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Création du journal impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteJournal({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/journals/${encodeURIComponent(id)}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async seedDefaults({ commit, dispatch }: any, successMessage: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_SEEDING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/seed`, {}, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Initialisation impossible.'));
      } finally {
        commit('SET_SEEDING', false);
      }
    },
  },
});
