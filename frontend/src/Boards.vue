<script setup>
import { computed, ref } from 'vue';
import { sets, title } from './ui';
import { roleHome } from './navigation';
const props = defineProps({ data: Object, view: String, allowed: Array });
const emit = defineEmits(['detail']);
const group = ref(''),
  q = ref('');
const keyMap = {
  entries: 'entries',
  orders: 'orders',
  policyApplications: 'policies',
  demands: 'demands',
  cooperations: 'projects',
  bills: 'bills',
  bookings: 'space',
};
const rows = computed(() =>
  Object.entries(keyMap).flatMap(([k, view]) =>
    (props.data[k] || []).map((r) => ({ k, r, view, title: title(r, k, props.data) })),
  ),
);
const filtered = computed(() =>
  rows.value.filter(
    (o) =>
      (!group.value || o.k === group.value) &&
      [o.title, o.r.status, o.r.managerName, o.r.requirement].join(' ').includes(q.value.trim()),
  ),
);
const role = computed(() => props.data.currentUser.role);
const operational = computed(() => {
  const d = props.data;
  return [
    ['在孵企业', d.enterprises.filter((e) => e.status === '在孵').length],
    ['可转化成果', d.achievements.filter((a) => a.status === '可转化').length],
    ['技术合同金额（元）', d.cooperations.reduce((sum, p) => sum + p.amount, 0)],
    [
      '服务完成率',
      Math.round((100 * d.orders.filter((o) => o.status === '已完成').length) / (d.orders.length || 1)) +
        '%',
    ],
  ];
});
const metrics = computed(() => {
  const d = props.data;
  const count = (rows, ...states) => rows.filter((r) => states.includes(r.status)).length;
  const enterprise = d.enterprises[0] || {};
  const indicators = {
    enterprise: [
      ['综合成长得分', enterprise.growthScore || 0],
      ['已使用服务', enterprise.serviceCount || 0],
      ['政策申报', d.policyApplications.length],
      ['知识产权', enterprise.ipCount || 0],
    ],
    park: operational.value,
    system: [
      ['账号', d.users.length],
      ['系统配置', d.configs.length],
      ['最近审计记录', d.auditLogs.length],
      ['最近 AI 调用', d.aiLogs.length],
    ],
    provider: [
      ['待报价', count(d.orders, '待报价')],
      ['服务交付中', count(d.orders, '服务中', '整改中')],
      ['待撮合项目', count(d.cooperations, '待撮合')],
      ['进行中项目', d.cooperations.filter((p) => !['待撮合', '已完成'].includes(p.status)).length],
    ],
    university: [
      ['成果档案', d.achievements.filter((a) => a.ownerUserId === d.currentUser.id).length],
      ['可转化成果', count(d.achievements, '可转化')],
      ['企业开放需求', d.demands.filter((r) => r.status !== '已解决').length],
      ['合作项目', d.cooperations.length],
    ],
  };
  return indicators[role.value] || [];
});
const todos = computed(() =>
  rows.value.filter(({ r }) =>
    [
      '待初审',
      '待确认',
      '待报价',
      '待派单',
      '待验收',
      '待核销',
      '待撮合',
      '待支付',
      '待补正',
      '复审中',
    ].includes(r.status),
  ),
);
const distributions = computed(() =>
  ['orders', 'enterprises', 'cooperations', 'policyApplications', 'bills'].map((k) => {
    const counts = {};
    for (const row of props.data[k] || []) {
      const value = k === 'enterprises' ? row.stage : row.status;
      counts[value] = (counts[value] || 0) + 1;
    }
    return { k, counts, total: props.data[k].length };
  }),
);
function csv() {
  const values = [
    ['业务', '事项', '状态', '更新时间'],
    ...filtered.value.map((o) => [sets[o.k], o.title, o.r.status, o.r.updatedAt || o.r.createdAt || '']),
  ];
  const text = values
    .map((a) =>
      a
        .map(
          (s) =>
            '"' +
            String(s ?? '')
              .replace(/^[=+@-]/, "'$&")
              .replace(/"/g, '""') +
            '"',
        )
        .join(','),
    )
    .join('\r\n');
  const url = URL.createObjectURL(new Blob(['\ufeff', text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = '园区业务流程.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
</script>
<template>
  <template v-if="view === 'dashboard'">
    <h1>{{ roleHome[role] }}</h1>
    <div class="metrics">
      <div v-for="[label, value] in metrics" :key="label">
        <small>{{ label }}</small>
        <b>{{ value.toLocaleString() }}</b>
      </div>
    </div>
    <section class="panel">
      <h3>
        待跟进事项
        <small>{{ todos.length }}</small>
      </h3>
      <button
        class="entryline"
        v-for="o in todos.slice(0, 10)"
        :key="o.k + o.r.id"
        @click="emit('detail', o.k, o.r)"
      >
        <b>{{ o.title }}</b>
        <small>{{ sets[o.k] }} · {{ o.r.status }}</small>
      </button>
      <p v-if="!todos.length" class="empty">当前没有待跟进事项</p>
    </section>
  </template>
  <template v-else-if="view === 'data'">
    <h1>园区数据看板</h1>
    <div class="metrics">
      <div v-for="[label, value] in operational" :key="label">
        <small>{{ label }}</small>
        <b>{{ value.toLocaleString() }}</b>
      </div>
    </div>
    <div class="portal-grid">
      <section v-for="d in distributions" :key="d.k" class="panel">
        <h3>
          {{ sets[d.k] }}
          <small>{{ d.total }} 条</small>
        </h3>
        <div class="bar" v-for="(count, name) in d.counts" :key="name">
          <span>{{ name }}</span>
          <div><i :style="{ width: Math.round((count / d.total) * 100) + '%' }" /></div>
          <strong>{{ count }}</strong>
        </div>
      </section>
    </div>
  </template>
  <template v-else>
    <h1>协同流程</h1>
    <div class="row-tools">
      <label>
        业务
        <select v-model="group">
          <option value="">全部业务</option>
          <option v-for="(_, k) in keyMap" :key="k" :value="k">{{ sets[k] }}</option>
        </select>
      </label>
      <label>
        查找事项
        <input v-model="q" type="search" placeholder="标题、状态或负责人" />
      </label>
      <button class="secondary" @click="csv">导出 CSV</button>
    </div>
    <div class="panel">
      <button
        v-for="o in filtered"
        :key="o.k + o.r.id"
        class="entryline"
        @click="emit('detail', o.k, o.r)"
      >
        <b>{{ o.title }}</b>
        <small>
          {{ sets[o.k] }} · {{ o.r.status }} ·
          {{
            o.r.nextAction ||
            o.r.result ||
            o.r.requirement ||
            o.r.materials ||
            o.r.purpose ||
            '查看业务详情'
          }}
        </small>
      </button>
      <p v-if="!filtered.length" class="empty">暂无匹配流程</p>
    </div>
  </template>
</template>
