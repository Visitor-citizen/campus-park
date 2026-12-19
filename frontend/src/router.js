import { createRouter, createWebHistory } from 'vue-router';
import Portal from './Portal.vue';
import Login from './Login.vue';
import Workspace from './Workspace.vue';

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Portal },
    { path: '/login', component: Login },
    { path: '/workspace/:view?', component: Workspace },
    { path: '/:pathMatch(.*)*', component: { template: '' }, redirect: '/?missing=1' },
  ],
  scrollBehavior: () => ({ top: 0 }),
});
