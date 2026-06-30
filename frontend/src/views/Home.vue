<template>
  <div class="home-container">
    <!-- 背景装饰 -->
    <div class="bg-decoration">
      <div class="circle circle-1"></div>
      <div class="circle circle-2"></div>
      <div class="circle circle-3"></div>
    </div>

    <!-- 页面标题 -->
    <div class="page-header">
      <div class="icon-wrapper">
        <span class="icon">✈️</span>
      </div>
      <h1 class="page-title">智能旅行助手</h1>
      <p class="page-subtitle">地图检索、小红书灵感与AI行程生成协同工作，让每一次出行都更顺路也更有意思</p>
      <div class="hero-badges">
        <span class="hero-badge">高德地图检索</span>
        <span class="hero-badge">小红书笔记参考</span>
        <span class="hero-badge">按天生成完整行程</span>
      </div>
      <div class="header-actions">
        <a-button class="secondary-button" size="large" @click="goToRecommendations">
          浏览推荐地点
        </a-button>
      </div>
    </div>

    <div class="planner-stage">
      <a-card class="form-card" :bordered="false">
        <div class="workspace-heading">
          <div>
            <div class="workspace-eyebrow">AI 规划工作台</div>
            <h2 class="workspace-title">一步填需求，自动生成能落地的旅行计划</h2>
          </div>
          <div class="workspace-pill">主流程已接入地图与小红书灵感</div>
        </div>

        <a-form :model="formData" layout="vertical" @finish="handleSubmit">
        <!-- 第一步:目的地和日期 -->
        <div class="form-section">
          <div class="section-header">
            <span class="section-icon">📍</span>
            <span class="section-title">目的地与日期</span>
          </div>

          <a-row :gutter="24">
            <a-col :span="8">
              <a-form-item
                name="city"
                :rules="[{ required: true, message: '请输入目的地城市' }]"
              >
                <template #label>
                  <span class="form-label">目的地城市</span>
                </template>
                <a-input
                  v-model:value="formData.city"
                  placeholder="例如: 北京"
                  size="large"
                  class="custom-input"
                >
                  <template #prefix>
                    <span style="color: #6b7280">🏙️</span>
                  </template>
                </a-input>
                <div v-if="destinationHistory.length" class="destination-history">
                  <button
                    v-for="city in destinationHistory"
                    :key="city"
                    type="button"
                    class="destination-history-chip"
                    :class="{ active: formData.city === city }"
                    @click="useHistoryDestination(city)"
                  >
                    {{ city }}
                  </button>
                </div>
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item
                name="start_date"
                :rules="[{ required: true, message: '请选择开始日期' }]"
              >
                <template #label>
                  <span class="form-label">开始日期</span>
                </template>
                <a-date-picker
                  v-model:value="formData.start_date"
                  style="width: 100%"
                  size="large"
                  class="custom-input"
                  placeholder="选择日期"
                />
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item
                name="end_date"
                :rules="[{ required: true, message: '请选择结束日期' }]"
              >
                <template #label>
                  <span class="form-label">结束日期</span>
                </template>
                <a-date-picker
                  v-model:value="formData.end_date"
                  style="width: 100%"
                  size="large"
                  class="custom-input"
                  placeholder="选择日期"
                />
              </a-form-item>
            </a-col>
            <a-col :span="4">
              <a-form-item>
                <template #label>
                  <span class="form-label">旅行天数</span>
                </template>
                <div class="days-display-compact">
                  <span class="days-value">{{ formData.travel_days }}</span>
                  <span class="days-unit">天</span>
                </div>
              </a-form-item>
            </a-col>
          </a-row>
        </div>

        <!-- 第二步:偏好设置 -->
        <div class="form-section">
          <div class="section-header">
            <span class="section-icon">⚙️</span>
            <span class="section-title">偏好设置</span>
          </div>

          <a-row :gutter="24">
            <a-col :span="6">
              <a-form-item name="travel_companions">
                <template #label>
                  <span class="form-label">出行类型</span>
                </template>
                <a-select
                  v-model:value="formData.travel_companions"
                  size="large"
                  class="custom-select"
                >
                  <a-select-option value="个人旅行"
                    >🧍 个人旅行</a-select-option
                  >
                  <a-select-option value="朋友旅行"
                    >👫 朋友旅行</a-select-option
                  >
                  <a-select-option value="家庭旅行"
                    >👨‍👩‍👧‍👦 家庭旅行</a-select-option
                  >
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item name="itinerary_pace">
                <template #label>
                  <span class="form-label">行程节奏</span>
                </template>
                <a-select
                  v-model:value="formData.itinerary_pace"
                  size="large"
                  class="custom-select"
                >
                  <a-select-option value="紧凑一些"
                    >⚡ 紧凑一些</a-select-option
                  >
                  <a-select-option value="适中"
                    >⚖️ 适中</a-select-option
                  >
                  <a-select-option value="轻松一些"
                    >🌿 轻松一些</a-select-option
                  >
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item name="budget_level">
                <template #label>
                  <span class="form-label">预算档位</span>
                </template>
                <a-select
                  v-model:value="formData.budget_level"
                  size="large"
                  class="custom-select"
                >
                  <a-select-option value="经济型"
                    >🪙 经济型</a-select-option
                  >
                  <a-select-option value="适中"
                    >💼 适中</a-select-option
                  >
                  <a-select-option value="品质型"
                    >✨ 品质型</a-select-option
                  >
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item name="transportation">
                <template #label>
                  <span class="form-label">交通方式</span>
                </template>
                <a-select
                  v-model:value="formData.transportation"
                  size="large"
                  class="custom-select"
                >
                  <a-select-option value="公共交通"
                    >🚇 公共交通</a-select-option
                  >
                  <a-select-option value="自驾">🚗 自驾</a-select-option>
                  <a-select-option value="步行">🚶 步行</a-select-option>
                  <a-select-option value="混合">🔀 混合</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
          </a-row>

          <a-row :gutter="24">
            <a-col :span="12">
              <a-form-item name="accommodation">
                <template #label>
                  <span class="form-label">住宿偏好</span>
                </template>
                <a-select
                  v-model:value="formData.accommodation"
                  size="large"
                  class="custom-select"
                >
                  <a-select-option value="经济型酒店"
                    >💰 经济型酒店</a-select-option
                  >
                  <a-select-option value="舒适型酒店"
                    >🏨 舒适型酒店</a-select-option
                  >
                  <a-select-option value="豪华酒店"
                    >⭐ 豪华酒店</a-select-option
                  >
                  <a-select-option value="民宿">🏡 民宿</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :span="12">
              <a-form-item name="preferences">
                <template #label>
                  <span class="form-label">旅行偏好</span>
                </template>
                <div class="preference-tags">
                  <a-checkbox-group
                    v-model:value="formData.preferences"
                    class="custom-checkbox-group"
                  >
                    <a-checkbox value="历史文化" class="preference-tag"
                      >🏛️ 历史文化</a-checkbox
                    >
                    <a-checkbox value="自然风光" class="preference-tag"
                      >🏞️ 自然风光</a-checkbox
                    >
                    <a-checkbox value="美食" class="preference-tag"
                      >🍜 美食</a-checkbox
                    >
                    <a-checkbox value="购物" class="preference-tag"
                      >🛍️ 购物</a-checkbox
                    >
                    <a-checkbox value="艺术" class="preference-tag"
                      >🎨 艺术</a-checkbox
                    >
                    <a-checkbox value="休闲" class="preference-tag"
                      >☕ 休闲</a-checkbox
                    >
                  </a-checkbox-group>
                </div>
              </a-form-item>
            </a-col>
          </a-row>
        </div>

        <!-- 第三步:额外要求 -->
        <div class="form-section">
          <div class="section-header">
            <span class="section-icon">💬</span>
            <span class="section-title">额外要求</span>
          </div>

          <a-form-item name="free_text_input">
            <a-textarea
              v-model:value="formData.free_text_input"
              placeholder="请输入您的额外要求,例如:想去看升旗、需要无障碍设施、对海鲜过敏等..."
              :rows="3"
              size="large"
              class="custom-textarea"
            />
          </a-form-item>
        </div>

        <!-- 提交按钮 -->
        <a-form-item>
          <a-button
            type="primary"
            html-type="submit"
            :loading="loading"
            size="large"
            block
            class="submit-button"
          >
            <template v-if="!loading">
              <span class="button-icon">🚀</span>
              <span>开始规划我的旅行</span>
            </template>
            <template v-else>
              <span>正在生成中...</span>
            </template>
          </a-button>
        </a-form-item>

        <!-- 加载进度条 -->
        <a-form-item v-if="loading">
          <div class="loading-container">
            <a-progress
              :percent="loadingProgress"
              status="active"
              :stroke-color="{
                '0%': '#9ca3af',
                '100%': '#111827',
              }"
              :stroke-width="10"
            />
            <p class="loading-status">
              {{ loadingStatus }}
            </p>
            <div class="stream-preview">
              <div class="stream-preview-label">规划进度</div>
              <div class="stream-steps">
                <div
                  v-for="item in progressSteps"
                  :key="item.key"
                  class="stream-step"
                  :class="item.state"
                >
                  <div class="stream-step-dot"></div>
                  <div class="stream-step-body">
                    <div class="stream-step-title">{{ item.title }}</div>
                    <div class="stream-step-text">{{ item.text }}</div>
                  </div>
                </div>
              </div>
              <div v-if="streamPreview" class="stream-summary">
                {{ streamPreview }}
              </div>
              <div v-if="streamLogs.length" class="stream-log-panel">
                <div class="stream-log-label">当前处理日志</div>
                <div class="stream-log-list">
                  <div
                    v-for="(log, index) in streamLogs"
                    :key="`${log.time}-${index}`"
                    class="stream-log-item"
                    :class="log.level"
                  >
                    <div class="stream-log-meta">
                      <span class="stream-log-time">{{ log.time }}</span>
                      <span class="stream-log-title">{{ log.title }}</span>
                    </div>
                    <div class="stream-log-detail">{{ log.detail }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </a-form-item>
        </a-form>
      </a-card>

      <aside class="inspiration-column">
        <div class="inspiration-stack">
          <section class="inspiration-panel overview-panel">
            <div class="panel-eyebrow">灵感侧栏</div>
            <h3 class="panel-title">像携程那样先给你目的地灵感，再一键带入主流程</h3>
            <p class="panel-copy">
              右侧这些热门目的地都可以直接“添加到目的地”，适合先逛灵感、再生成计划。
            </p>
            <div class="capability-grid">
              <div class="capability-card">
                <div class="capability-label">路线检索</div>
                <div class="capability-value">高德地图</div>
              </div>
              <div class="capability-card">
                <div class="capability-label">内容灵感</div>
                <div class="capability-value">小红书笔记</div>
              </div>
              <div class="capability-card">
                <div class="capability-label">输出结果</div>
                <div class="capability-value">按天行程</div>
              </div>
            </div>
          </section>

          <section class="inspiration-panel destinations-panel">
            <div class="panel-header">
              <div>
                <div class="panel-eyebrow">热门目的地</div>
                <h3 class="panel-title">主流目的地推荐</h3>
              </div>
              <span class="panel-meta">点击即可添加</span>
            </div>
            <div class="destination-card-list">
              <article
                v-for="destination in featuredDestinations"
                :key="destination.city"
                class="destination-card"
                :class="destination.accent"
              >
                <div class="destination-card-top">
                  <span class="destination-icon">{{ destination.icon }}</span>
                  <span class="destination-country">{{ destination.country }}</span>
                </div>
                <div class="destination-name">{{ destination.city }}</div>
                <div class="destination-vibe">{{ destination.vibe }}</div>
                <p class="destination-summary">{{ destination.summary }}</p>
                <div class="destination-tags">
                  <span
                    v-for="tag in destination.tags"
                    :key="`${destination.city}-${tag}`"
                    class="destination-tag"
                  >
                    {{ tag }}
                  </span>
                </div>
                <button
                  type="button"
                  class="destination-action"
                  @click="applyDestination(destination)"
                >
                  添加到目的地
                </button>
              </article>
            </div>
          </section>

          <section class="inspiration-panel themes-panel">
            <div class="panel-header">
              <div>
                <div class="panel-eyebrow">玩法模板</div>
                <h3 class="panel-title">主流出行主题</h3>
              </div>
            </div>
            <div class="theme-list">
              <button
                v-for="theme in travelThemes"
                :key="theme.name"
                type="button"
                class="theme-card"
                @click="applyTheme(theme.preferences)"
              >
                <div class="theme-name">{{ theme.name }}</div>
                <div class="theme-desc">{{ theme.description }}</div>
              </button>
            </div>
          </section>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, reactive, watch } from "vue";
import { useRouter } from "vue-router";
import { message } from "ant-design-vue";
import { generateTripPlanStream } from "@/services/api";
import type { TripPlanStreamEvent } from "@/services/api";
import type { TripFormData } from "@/types";
import type { Dayjs } from "dayjs";

interface TripFormState
  extends Omit<TripFormData, "start_date" | "end_date"> {
  start_date: Dayjs | null;
  end_date: Dayjs | null;
}

interface FeaturedDestination {
  city: string;
  country: string;
  vibe: string;
  summary: string;
  tags: string[];
  icon: string;
  accent: string;
  suggestedPreferences: string[];
}

interface TravelTheme {
  name: string;
  description: string;
  preferences: string[];
}

const router = useRouter();
const loading = ref(false);
const loadingProgress = ref(0);
const loadingStatus = ref("");
const streamPreview = ref("");
const currentStep = ref("init");
const streamLogs = ref<
  Array<{
    time: string;
    title: string;
    detail: string;
    level: string;
  }>
>([]);
const destinationHistory = ref<string[]>([]);

const featuredDestinations: FeaturedDestination[] = [
  {
    city: "东京",
    country: "日本",
    vibe: "城市漫游 + 展览 + 深夜食堂",
    summary: "适合第一次去日本时做一条节奏顺、体验密度高的经典路线。",
    tags: ["艺术", "美食", "购物"],
    icon: "🗼",
    accent: "accent-slate",
    suggestedPreferences: ["艺术", "美食", "购物"],
  },
  {
    city: "大阪",
    country: "日本",
    vibe: "街头美食 + 乐园 + 夜生活",
    summary: "吃喝玩乐都很集中，适合朋友结伴或者轻松型出游。",
    tags: ["美食", "购物", "休闲"],
    icon: "🐙",
    accent: "accent-warm",
    suggestedPreferences: ["美食", "购物", "休闲"],
  },
  {
    city: "曼谷",
    country: "泰国",
    vibe: "周末市集 + 按摩 + 夜市",
    summary: "性价比高，路线容易排，适合把吃喝休闲和打卡一起兼顾。",
    tags: ["美食", "休闲", "购物"],
    icon: "🌴",
    accent: "accent-gold",
    suggestedPreferences: ["美食", "休闲", "购物"],
  },
  {
    city: "新加坡",
    country: "新加坡",
    vibe: "亲子友好 + 城市花园 + 多元美食",
    summary: "动线规整、交通清晰，适合家庭旅行和第一次出境游。",
    tags: ["家庭旅行", "美食", "休闲"],
    icon: "🦁",
    accent: "accent-emerald",
    suggestedPreferences: ["美食", "休闲", "艺术"],
  },
  {
    city: "北京",
    country: "中国",
    vibe: "中轴线 + 博物馆 + 老城味道",
    summary: "历史文化浓度很高，也适合把热门馆展和城市散步结合起来。",
    tags: ["历史文化", "美食", "艺术"],
    icon: "🏯",
    accent: "accent-ink",
    suggestedPreferences: ["历史文化", "美食", "艺术"],
  },
  {
    city: "巴厘岛",
    country: "印度尼西亚",
    vibe: "度假放空 + 海边日落 + SPA",
    summary: "适合把行程节奏放慢，围绕海景、酒店和疗愈体验来安排。",
    tags: ["自然风光", "休闲", "品质型"],
    icon: "🌊",
    accent: "accent-ocean",
    suggestedPreferences: ["自然风光", "休闲"],
  },
];

const travelThemes: TravelTheme[] = [
  {
    name: "经典城市漫游",
    description: "优先地标、博物馆、城市街区和代表性餐厅。",
    preferences: ["历史文化", "艺术"],
  },
  {
    name: "美食集中打卡",
    description: "更关注热门小吃、夜市、咖啡馆和排队店。",
    preferences: ["美食", "休闲"],
  },
  {
    name: "度假放空路线",
    description: "降低赶路密度，把体验重点放在景观和恢复感上。",
    preferences: ["自然风光", "休闲"],
  },
];

const progressSteps = computed(() => {
  const stepOrder = ["init", "attractions", "inspiration", "weather", "hotel", "planner", "complete"];
  const currentIndex = stepOrder.indexOf(currentStep.value);

  return [
    {
      key: "attractions",
      title: "搜索景点",
      text:
        currentStep.value === "attractions"
          ? "正在根据你的偏好筛选适合去的地方。"
          : currentIndex > stepOrder.indexOf("attractions")
            ? "已完成景点筛选，正在用于后续规划。"
            : "会优先结合目的地与兴趣偏好挑选景点。",
      state:
        currentStep.value === "attractions"
          ? "active"
          : currentIndex > stepOrder.indexOf("attractions")
            ? "done"
            : "pending",
    },
    {
      key: "inspiration",
      title: "整理小红书灵感",
      text:
        currentStep.value === "inspiration"
          ? "正在汇总近期热门笔记、路线灵感和避坑提醒。"
          : currentIndex > stepOrder.indexOf("inspiration")
            ? "小红书灵感已经纳入主流程参考。"
            : "会把热门笔记里值得参考的玩法和餐饮点位一起整理进来。",
      state:
        currentStep.value === "inspiration"
          ? "active"
          : currentIndex > stepOrder.indexOf("inspiration")
            ? "done"
            : "pending",
    },
    {
      key: "weather",
      title: "检查天气",
      text:
        currentStep.value === "weather"
          ? "正在查看出行日期的天气，减少行程踩雷。"
          : currentIndex > stepOrder.indexOf("weather")
            ? "天气信息已纳入行程考虑。"
            : "会结合天气安排室内外活动比例。",
      state:
        currentStep.value === "weather"
          ? "active"
          : currentIndex > stepOrder.indexOf("weather")
            ? "done"
            : "pending",
    },
    {
      key: "hotel",
      title: "匹配住宿",
      text:
        currentStep.value === "hotel"
          ? "正在结合住宿偏好与行程动线推荐落脚点。"
          : currentIndex > stepOrder.indexOf("hotel")
            ? "住宿建议已整理完成。"
            : "会综合区域、出行便利性和偏好来推荐。",
      state:
        currentStep.value === "hotel"
          ? "active"
          : currentIndex > stepOrder.indexOf("hotel")
            ? "done"
            : "pending",
    },
    {
      key: "planner",
      title: "整理行程",
      text:
        currentStep.value === "planner"
          ? "正在生成按天安排、预算和出行建议。"
          : currentStep.value === "complete"
            ? "你的旅行计划已经整理好了。"
            : "会把景点、天气和住宿整合成完整计划。",
      state:
        currentStep.value === "planner"
          ? "active"
          : currentIndex > stepOrder.indexOf("planner")
            ? "done"
            : "pending",
    },
  ];
});

const formData = reactive<TripFormState>({
  city: "",
  start_date: null,
  end_date: null,
  travel_days: 1,
  travel_companions: "个人旅行",
  itinerary_pace: "轻松一些",
  budget_level: "适中",
  transportation: "公共交通",
  accommodation: "经济型酒店",
  preferences: [],
  free_text_input: "",
});

// 监听日期变化,自动计算旅行天数
watch([() => formData.start_date, () => formData.end_date], ([start, end]) => {
  if (start && end) {
    const days = end.diff(start, "day") + 1;
    if (days > 0 && days <= 30) {
      formData.travel_days = days;
    } else if (days > 30) {
      message.warning("旅行天数不能超过30天");
      formData.end_date = null;
    } else {
      message.warning("结束日期不能早于开始日期");
      formData.end_date = null;
    }
  }
});

const rememberDestination = (city: string) => {
  destinationHistory.value = [
    city,
    ...destinationHistory.value.filter((item) => item !== city),
  ].slice(0, 6);
};

const applyTheme = (preferences: string[]) => {
  formData.preferences = Array.from(
    new Set([...formData.preferences, ...preferences]),
  ).slice(0, 4);
};

const applyDestination = (destination: FeaturedDestination) => {
  formData.city = destination.city;
  rememberDestination(destination.city);
  if (!formData.preferences.length) {
    formData.preferences = destination.suggestedPreferences.slice(0, 3);
  }
  message.success(`已将 ${destination.city} 添加到目的地`);
};

const useHistoryDestination = (city: string) => {
  formData.city = city;
  rememberDestination(city);
};

const handleSubmit = async () => {
  if (!formData.start_date || !formData.end_date) {
    message.error("请选择日期");
    return;
  }

  loading.value = true;
  loadingProgress.value = 5;
  loadingStatus.value = "正在初始化...";
  streamPreview.value = "我们正在为你准备一份更顺路、也更容易执行的旅行计划。";
  currentStep.value = "init";
  streamLogs.value = [];

  try {
    const requestData: TripFormData = {
      city: formData.city,
      start_date: formData.start_date.format("YYYY-MM-DD"),
      end_date: formData.end_date.format("YYYY-MM-DD"),
      travel_days: formData.travel_days,
      travel_companions: formData.travel_companions,
      itinerary_pace: formData.itinerary_pace,
      budget_level: formData.budget_level,
      transportation: formData.transportation,
      accommodation: formData.accommodation,
      preferences: formData.preferences,
      free_text_input: formData.free_text_input,
    };

    const response = await generateTripPlanStream(requestData, {
      onEvent: (event) => {
        if (event.type === "progress") {
          currentStep.value = event.step ?? currentStep.value;
          loadingProgress.value = event.progress ?? loadingProgress.value;
          loadingStatus.value = event.message ?? loadingStatus.value;

          if (event.step === "attractions") {
            streamPreview.value = "先帮你找到值得去的地方，再继续看天气和住宿。";
          } else if (event.step === "inspiration") {
            streamPreview.value = "正在整理小红书上的路线灵感、热门餐厅和近期避坑提醒。";
          } else if (event.step === "weather") {
            streamPreview.value = "正在把天气因素考虑进去，尽量让每日安排更合理。";
          } else if (event.step === "hotel") {
            streamPreview.value = "正在补充住宿建议，保证行程动线更顺。";
          } else if (event.step === "planner") {
            streamPreview.value = "核心行程生成中，马上就能看到完整计划。";
          } else if (event.step === "complete") {
            streamPreview.value = "旅行计划已经生成完成，马上为你打开结果页。";
          }
        }

        if (event.type === "log") {
          appendStreamLog(event);
        }

        if (event.type === "chunk" && event.content) {
          currentStep.value = "planner";
          if (loadingProgress.value < 90) {
            loadingProgress.value = 90;
          }
          loadingStatus.value = "正在整理最终行程...";
          streamPreview.value = "正在润色每日安排、预算与建议内容，让结果更清晰易读。";
        }

        if (event.type === "result") {
          currentStep.value = "complete";
          loadingProgress.value = 100;
          loadingStatus.value = "✅ 完成!";
        }
      },
    });

    if (response.success && response.data) {
      // 保存到sessionStorage
      sessionStorage.setItem("tripPlan", JSON.stringify(response.data));

      message.success("旅行计划生成成功!");

      // 短暂延迟后跳转
      setTimeout(() => {
        router.push("/result");
      }, 500);
    } else {
      message.error(response.message || "生成失败");
    }
  } catch (error: any) {
    message.error(error.message || "生成旅行计划失败,请稍后重试");
  } finally {
    setTimeout(() => {
      loading.value = false;
      loadingProgress.value = 0;
      loadingStatus.value = "";
      streamPreview.value = "";
      currentStep.value = "init";
      streamLogs.value = [];
    }, 1000);
  }
};

const appendStreamLog = (event: TripPlanStreamEvent) => {
  const time = new Date().toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  streamLogs.value = [
    ...streamLogs.value,
    {
      time,
      title: event.title || "处理中",
      detail: event.detail || event.message || "正在处理当前步骤。",
      level: event.level || "info",
    },
  ].slice(-10);
};

const goToRecommendations = () => {
  router.push("/recommendations");
};
</script>

<style scoped>
.home-container {
  min-height: 100vh;
  background:
    radial-gradient(circle at top, rgba(255, 255, 255, 0.88), transparent 30%),
    linear-gradient(180deg, #fafafa 0%, #f1f3f5 100%);
  padding: 56px 24px 72px;
  position: relative;
  overflow: hidden;
}

.bg-decoration {
  position: absolute;
  inset: 0;
  opacity: 0.7;
  width: 100%;
  height: 100%;
  pointer-events: none;
  overflow: hidden;
}

.circle {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.95) 0%, rgba(229, 231, 235, 0.45) 72%, transparent 100%);
  filter: blur(4px);
  animation: float 18s infinite ease-in-out;
}

.circle-1 {
  width: 320px;
  height: 320px;
  top: -120px;
  left: -140px;
  animation-delay: 0s;
}

.circle-2 {
  width: 240px;
  height: 240px;
  top: 12%;
  right: -80px;
  animation-delay: 5s;
}

.circle-3 {
  width: 200px;
  height: 200px;
  bottom: -60px;
  left: 24%;
  animation-delay: 10s;
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0) rotate(0deg);
  }
  50% {
    transform: translateY(-30px) rotate(180deg);
  }
}

/* 页面标题 */
.page-header {
  text-align: center;
  margin-bottom: 40px;
  animation: fadeInDown 0.8s ease-out;
  position: relative;
  z-index: 1;
}

.icon-wrapper {
  margin-bottom: 16px;
}

.icon {
  font-size: 56px;
  display: inline-block;
  filter: grayscale(0.2);
}

.page-title {
  font-size: 48px;
  font-weight: 700;
  color: #111827;
  margin-bottom: 12px;
  letter-spacing: -0.03em;
}

.page-subtitle {
  font-size: 17px;
  color: #6b7280;
  margin: 0;
  font-weight: 400;
}

.hero-badges {
  margin-top: 18px;
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
}

.hero-badge {
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(17, 24, 39, 0.08);
  color: #4b5563;
  font-size: 13px;
}

.header-actions {
  margin-top: 18px;
}

.planner-stage {
  max-width: 1460px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 24px;
  align-items: start;
  position: relative;
  z-index: 1;
}

.form-card {
  max-width: none;
  margin: 0;
  border-radius: 28px;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.08);
  animation: fadeInUp 0.8s ease-out;
  backdrop-filter: blur(14px);
  background: rgba(255, 255, 255, 0.9) !important;
  border: 1px solid rgba(17, 24, 39, 0.06);
}

.form-card :deep(.ant-card-body) {
  padding: 30px 30px 92px;
}

.workspace-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 24px;
}

.workspace-eyebrow,
.panel-eyebrow {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #6b7280;
  text-transform: uppercase;
}

.workspace-title {
  margin: 10px 0 0;
  font-size: 28px;
  line-height: 1.2;
  color: #111827;
}

.workspace-pill {
  padding: 10px 14px;
  border-radius: 999px;
  background: linear-gradient(135deg, #111827, #374151);
  color: #ffffff;
  font-size: 13px;
  white-space: nowrap;
}

.inspiration-column {
  min-width: 0;
}

.inspiration-stack {
  position: sticky;
  top: 24px;
  display: grid;
  gap: 15px;
}

.inspiration-panel {
  padding: 22px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(17, 24, 39, 0.08);
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.08);
}

.overview-panel {
  background:
    radial-gradient(circle at top right, rgba(255, 255, 255, 0.95), transparent 38%),
    linear-gradient(180deg, #f7f8fa 0%, #eef2f7 100%);
}

.panel-title {
  margin: 8px 0 0;
  font-size: 22px;
  line-height: 1.25;
  color: #111827;
}

.panel-copy {
  margin: 12px 0 0;
  color: #6b7280;
  line-height: 1.7;
  font-size: 14px;
}

.panel-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.panel-meta {
  color: #9ca3af;
  font-size: 12px;
}

.destinations-panel {
  display: flex;
  flex-direction: column;
  max-height: 560px;
}

.destinations-panel .destination-card-list {
  max-height: 430px;
  overflow-y: auto;
  padding-right: 8px;
  overscroll-behavior: contain;
}

.destinations-panel .destination-card-list::-webkit-scrollbar {
  width: 8px;
}

.destinations-panel .destination-card-list::-webkit-scrollbar-track {
  border: 1px dashed rgba(23, 32, 51, 0.18);
  border-radius: 999px;
  background: rgba(255, 250, 240, 0.74);
}

.destinations-panel .destination-card-list::-webkit-scrollbar-thumb {
  border: 1px solid rgba(23, 32, 51, 0.35);
  border-radius: 999px;
  background: #ffd166;
}

.capability-grid {
  margin-top: 16px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.capability-card {
  padding: 12px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(17, 24, 39, 0.06);
}

.capability-label {
  font-size: 12px;
  color: #9ca3af;
}

.capability-value {
  margin-top: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #111827;
}

.destination-card-list,
.theme-list {
  display: grid;
  gap: 12px;
}

.destination-card {
  padding: 16px;
  border-radius: 20px;
  border: 1px solid rgba(17, 24, 39, 0.06);
  background: #ffffff;
}

.destination-card.accent-slate {
  background: linear-gradient(135deg, rgba(15, 23, 42, 0.05), rgba(255, 255, 255, 0.95));
}

.destination-card.accent-warm {
  background: linear-gradient(135deg, rgba(245, 158, 11, 0.09), rgba(255, 255, 255, 0.95));
}

.destination-card.accent-gold {
  background: linear-gradient(135deg, rgba(251, 191, 36, 0.12), rgba(255, 255, 255, 0.95));
}

.destination-card.accent-emerald {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.11), rgba(255, 255, 255, 0.95));
}

.destination-card.accent-ink {
  background: linear-gradient(135deg, rgba(17, 24, 39, 0.08), rgba(255, 255, 255, 0.95));
}

.destination-card.accent-ocean {
  background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(255, 255, 255, 0.95));
}

.destination-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.destination-icon {
  font-size: 22px;
}

.destination-country {
  font-size: 12px;
  color: #6b7280;
}

.destination-name {
  margin-top: 12px;
  font-size: 22px;
  font-weight: 700;
  color: #111827;
}

.destination-vibe {
  margin-top: 6px;
  font-size: 13px;
  color: #4b5563;
}

.destination-summary {
  margin: 10px 0 0;
  font-size: 13px;
  color: #6b7280;
  line-height: 1.7;
}

.destination-tags {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.destination-tag {
  padding: 5px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(17, 24, 39, 0.08);
  font-size: 12px;
  color: #4b5563;
}

.destination-action,
.theme-card,
.destination-history-chip {
  transition: all 0.25s ease;
}

.destination-action {
  width: 100%;
  margin-top: 14px;
  padding: 10px 14px;
  border: none;
  border-radius: 14px;
  background: #111827;
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.destination-action:hover,
.theme-card:hover,
.destination-history-chip:hover {
  transform: translateY(-1px);
}

.theme-card {
  padding: 14px 16px;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  text-align: left;
  cursor: pointer;
}

.theme-name {
  font-size: 15px;
  font-weight: 600;
  color: #111827;
}

.theme-desc {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.6;
  color: #6b7280;
}

.form-section {
  margin-bottom: 44px;
  padding: 30px 24px;
  background: #fcfcfc;
  border-radius: 20px;
  border: 1px solid #e5e7eb;
  transition: all 0.3s ease;
}

.form-section:hover {
  box-shadow: 0 12px 28px rgba(15, 23, 42, 0.05);
}

.section-header {
  display: flex;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e5e7eb;
}

.section-icon {
  font-size: 20px;
  margin-right: 12px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #111827;
}

.form-label {
  font-size: 15px;
  font-weight: 500;
  color: #4b5563;
}

.custom-input :deep(.ant-input),
.custom-input :deep(.ant-picker) {
  padding-left: 12px;
  border-radius: 12px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  transition: all 0.3s ease;
}

.custom-input :deep(.ant-input:hover),
.custom-input :deep(.ant-picker:hover) {
  border-color: #9ca3af;
}

.custom-input :deep(.ant-input:focus),
.custom-input :deep(.ant-picker-focused) {
  border-color: #6b7280;
  box-shadow: 0 0 0 3px rgba(107, 114, 128, 0.12);
}

.custom-select :deep(.ant-select-selector) {
  border-radius: 12px !important;
  border: 1px solid #d1d5db !important;
  box-shadow: none !important;
  transition: all 0.3s ease;
}

.custom-select:hover :deep(.ant-select-selector) {
  border-color: #9ca3af !important;
}

.custom-select :deep(.ant-select-focused .ant-select-selector) {
  border-color: #6b7280 !important;
  box-shadow: 0 0 0 3px rgba(107, 114, 128, 0.12) !important;
}

.destination-history {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.destination-history-chip {
  padding: 7px 12px;
  border-radius: 999px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  color: #4b5563;
  font-size: 12px;
  cursor: pointer;
}

.destination-history-chip.active {
  background: #111827;
  color: #ffffff;
  border-color: #111827;
}

.days-display-compact {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 40px;
  padding: 8px 16px;
  background: #f3f4f6;
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  color: #111827;
}

.days-display-compact .days-value {
  font-size: 24px;
  font-weight: 700;
  margin-right: 4px;
}

.days-display-compact .days-unit {
  font-size: 14px;
  color: #6b7280;
}

.preference-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.custom-checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  width: 100%;
}

.preference-tag :deep(.ant-checkbox-wrapper) {
  margin: 0 !important;
  padding: 8px 16px;
  border: 1px solid #d1d5db;
  border-radius: 20px;
  transition: all 0.3s ease;
  background: #ffffff;
  font-size: 14px;
  color: #4b5563;
}

.preference-tag :deep(.ant-checkbox-wrapper:hover) {
  border-color: #9ca3af;
  background: #f9fafb;
}

.preference-tag :deep(.ant-checkbox-wrapper-checked) {
  border-color: #6b7280;
  background: #111827;
  color: #ffffff;
}

.custom-textarea :deep(.ant-input) {
  border-radius: 12px;
  border: 1px solid #d1d5db;
  transition: all 0.3s ease;
}

.custom-textarea :deep(.ant-input:hover) {
  border-color: #9ca3af;
}

.custom-textarea :deep(.ant-input:focus) {
  border-color: #6b7280;
  box-shadow: 0 0 0 3px rgba(107, 114, 128, 0.12);
}

.submit-button {
  height: 56px;
  border-radius: 16px;
  font-size: 17px;
  font-weight: 600;
  background: #111827;
  border: 1px solid #111827;
  box-shadow: 0 10px 24px rgba(17, 24, 39, 0.14);
  transition: all 0.3s ease;
}

.secondary-button {
  border-radius: 14px;
  border-color: #d1d5db;
  color: #374151;
  background: rgba(255, 255, 255, 0.9);
}

.submit-button:hover {
  background: #1f2937 !important;
  border-color: #1f2937 !important;
  box-shadow: 0 14px 28px rgba(17, 24, 39, 0.18);
}

.submit-button:active {
  transform: translateY(0);
}

.button-icon {
  margin-right: 8px;
  font-size: 20px;
}

/* 加载容器 */
.loading-container {
  text-align: center;
  padding: 24px;
  background: #f9fafb;
  border-radius: 16px;
  border: 1px dashed #9ca3af;
}

.loading-status {
  margin-top: 16px;
  color: #4b5563;
  font-size: 16px;
  font-weight: 500;
}

.stream-preview {
  margin-top: 18px;
  padding: 16px;
  text-align: left;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
}

.stream-preview-label {
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 600;
  color: #6b7280;
  letter-spacing: 0.04em;
}

.stream-steps {
  display: grid;
  gap: 12px;
}

.stream-step {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.stream-step-dot {
  width: 10px;
  height: 10px;
  margin-top: 7px;
  border-radius: 999px;
  background: #d1d5db;
  flex-shrink: 0;
}

.stream-step-body {
  flex: 1;
}

.stream-step-title {
  font-size: 14px;
  font-weight: 600;
  color: #111827;
}

.stream-step-text {
  margin-top: 4px;
  font-size: 13px;
  line-height: 1.6;
  color: #6b7280;
}

.stream-step.active .stream-step-dot {
  background: #111827;
  box-shadow: 0 0 0 4px rgba(17, 24, 39, 0.08);
}

.stream-step.done .stream-step-dot {
  background: #6b7280;
}

.stream-step.active .stream-step-title,
.stream-step.done .stream-step-title {
  color: #111827;
}

.stream-summary {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #e5e7eb;
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: #374151;
}

.stream-log-panel {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #e5e7eb;
}

.stream-log-label {
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 600;
  color: #6b7280;
  letter-spacing: 0.04em;
}

.stream-log-list {
  display: grid;
  gap: 10px;
  max-height: 240px;
  overflow: auto;
}

.stream-log-item {
  padding: 12px 14px;
  border-radius: 12px;
  background: #ffffff;
  border: 1px solid #e5e7eb;
}

.stream-log-item.info {
  border-color: #d1d5db;
}

.stream-log-item.success {
  border-color: #cbd5e1;
  background: #fafafa;
}

.stream-log-meta {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 6px;
}

.stream-log-time {
  font-size: 12px;
  color: #9ca3af;
  font-family: "SFMono-Regular", "Consolas", "Liberation Mono", monospace;
}

.stream-log-title {
  font-size: 13px;
  font-weight: 600;
  color: #111827;
}

.stream-log-detail {
  font-size: 13px;
  line-height: 1.65;
  color: #4b5563;
}

/* 动画 */
@keyframes fadeInDown {
  from {
    opacity: 0;
    transform: translateY(-30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 992px) {
  .page-title {
    font-size: 38px;
  }

  .page-subtitle {
    font-size: 15px;
  }

  .planner-stage {
    grid-template-columns: 1fr;
  }

  .inspiration-stack {
    position: static;
  }

  .form-card {
    border-radius: 22px;
  }

  .workspace-heading {
    flex-direction: column;
  }
}

@media (max-width: 768px) {
  .home-container {
    padding: 32px 14px 48px;
  }

  .page-header {
    margin-bottom: 28px;
  }

  .page-title {
    font-size: 32px;
  }

  .icon {
    font-size: 44px;
  }

  .hero-badges {
    justify-content: flex-start;
  }

  .workspace-title,
  .panel-title {
    font-size: 24px;
  }

  .capability-grid {
    grid-template-columns: 1fr;
  }

  .form-section {
    padding: 18px;
    margin-bottom: 20px;
  }

  :deep(.ant-col) {
    max-width: 100%;
    flex: 0 0 100%;
  }

}
</style>
