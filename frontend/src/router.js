import { createRouter, createWebHistory, createWebHashHistory } from 'vue-router';
import Portal from './Portal.vue';
import Login from './Login.vue';
import Workspace from './Workspace.vue';

const history =
  import.meta.env.VITE_DEMO === '1' ? createWebHashHistory() : createWebHistory();

export default createRouter({
  history,
  routes: [
    { path: '/', component: Portal },
    { path: '/login', component: Login },
    { path: '/workspace/:view?', component: Workspace },
    { path: '/:pathMatch(.*)*', component: { template: '' }, redirect: '/?missing=1' },
  ],
  scrollBehavior: () => ({ top: 0 }),
});
