export const roleNames = {
  park: '园区管理者',
  enterprise: '园区企业',
  system: '系统管理者',
  provider: '技术经理人 · 服务商',
  university: '高校科研团队',
};

export const roleDescriptions = {
  park: '统筹入驻审核、孵化服务与园区运营',
  enterprise: '按需点单，管理空间、政策与成长项目',
  system: '配置权限流程，守护安全与服务运行',
  provider: '承接服务订单，推动技术供需精准撮合',
  university: '发布科研成果，参与合作洽谈与转化',
};

export const roleNav = {
  park: [
    {
      label: '运营总览',
      view: 'dashboard',
      items: [
        { label: '工作台', view: 'dashboard' },
        { label: '协同流程', view: 'flows' },
        { label: '数据看板', view: 'data' },
      ],
    },
    {
      label: '入驻与成长',
      view: 'entries',
      items: [
        { label: '入驻管理', view: 'entries' },
        { label: '企业孵化', view: 'growth' },
      ],
    },
    {
      label: '服务与资源',
      view: 'services',
      items: [
        { label: '服务目录', view: 'services' },
        { label: '订单协同', view: 'orders' },
        { label: '活动管理', view: 'activities' },
        { label: '公共资源', view: 'resources' },
      ],
    },
    {
      label: '政策与资金',
      view: 'policies',
      items: [
        { label: '政策与申报', view: 'policies' },
        { label: '账单与核销', view: 'bills' },
      ],
    },
    {
      label: '产学研转化',
      view: 'demands',
      items: [
        { label: '技术需求', view: 'demands' },
        { label: '成果审核', view: 'achievements' },
        { label: '转化项目', view: 'projects' },
      ],
    },
  ],
  enterprise: [
    {
      label: '企业总览',
      view: 'dashboard',
      items: [
        { label: '工作台', view: 'dashboard' },
        { label: '协同流程', view: 'flows' },
      ],
    },
    {
      label: '空间与成长',
      view: 'space',
      items: [
        { label: '我的空间', view: 'space' },
        { label: '成长档案', view: 'growth' },
        { label: '活动报名', view: 'activities' },
        { label: '资源库', view: 'resources' },
      ],
    },
    {
      label: '服务协同',
      view: 'services',
      items: [
        { label: '服务下单', view: 'services' },
        { label: '订单与交付', view: 'orders' },
      ],
    },
    {
      label: '政策与资金',
      view: 'policies',
      items: [
        { label: '政策匹配', view: 'policies' },
        { label: '账单发票', view: 'bills' },
      ],
    },
    {
      label: '技术合作',
      view: 'demands',
      items: [
        { label: '技术需求', view: 'demands' },
        { label: '成果浏览', view: 'achievements' },
        { label: '我的项目', view: 'projects' },
      ],
    },
  ],
  system: [
    {
      label: '治理总览',
      view: 'dashboard',
      items: [
        { label: '工作台', view: 'dashboard' },
        { label: '流程监督', view: 'flows' },
      ],
    },
    { label: '权限与配置', view: 'admin', items: [{ label: '用户、角色与系统配置', view: 'admin' }] },
    { label: '内容资源', view: 'resources', items: [{ label: '公共资源管理', view: 'resources' }] },
  ],
  provider: [
    {
      label: '服务总览',
      view: 'dashboard',
      items: [
        { label: '工作台', view: 'dashboard' },
        { label: '协同流程', view: 'flows' },
      ],
    },
    { label: '订单交付', view: 'orders', items: [{ label: '报价、沟通与交付', view: 'orders' }] },
    {
      label: '技术供需',
      view: 'demands',
      items: [
        { label: '需求分析', view: 'demands' },
        { label: '成果挖掘', view: 'achievements' },
      ],
    },
    {
      label: '转化与资源',
      view: 'projects',
      items: [
        { label: '撮合项目', view: 'projects' },
        { label: '公共资源', view: 'resources' },
      ],
    },
  ],
  university: [
    {
      label: '科研总览',
      view: 'dashboard',
      items: [
        { label: '工作台', view: 'dashboard' },
        { label: '协同流程', view: 'flows' },
      ],
    },
    { label: '科研成果', view: 'achievements', items: [{ label: '成果档案', view: 'achievements' }] },
    {
      label: '需求与合作',
      view: 'demands',
      items: [
        { label: '企业需求', view: 'demands' },
        { label: '合作洽谈', view: 'projects' },
      ],
    },
    {
      label: '活动与资源',
      view: 'activities',
      items: [
        { label: '产学研活动', view: 'activities' },
        { label: '公共资源', view: 'resources' },
      ],
    },
  ],
};

export const roleMenus = Object.fromEntries(
  Object.entries(roleNav).map(([role, groups]) => [role, groups.flatMap((group) => group.items)]),
);

export const roleHome = {
  park: '园区运营驾驶舱',
  enterprise: '企业成长工作台',
  system: '系统治理工作台',
  provider: '技术转移与服务工作台',
  university: '科研成果转化工作台',
};
