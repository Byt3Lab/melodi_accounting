// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'acc-root', component: EmptyView },
    { path: '/entries', name: 'acc-entries', component: EmptyView },
    { path: '/accounts', name: 'acc-accounts', component: EmptyView },
    { path: '/journals', name: 'acc-journals', component: EmptyView },
    { path: '/balance', name: 'acc-balance', component: EmptyView },
    { path: '*', name: 'acc-fallback', component: EmptyView },
  ],
});
