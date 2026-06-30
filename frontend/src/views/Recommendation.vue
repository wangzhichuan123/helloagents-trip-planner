<template>
  <div class="recommendation-page">
    <div class="page-header">
      <div>
        <div class="page-eyebrow">独立推荐页</div>
        <h1 class="page-title">推荐地点探索</h1>
        <p class="page-subtitle">
          根据目的地、偏好、同行方式和预算，从本地推荐库、小红书笔记，或者两者混合结果里找灵感。
        </p>
      </div>
      <a-space>
        <a-button size="large" class="ghost-button" @click="goHome">
          ← 返回 AI 规划
        </a-button>
      </a-space>
    </div>

    <div class="page-layout">
      <a-card class="filter-card" :bordered="false">
        <div class="filter-header">
          <div class="filter-title">筛选条件</div>
          <a-button type="primary" :loading="loading" @click="loadRecommendations">
            获取推荐
          </a-button>
        </div>

        <a-form layout="vertical">
          <a-row :gutter="18">
            <a-col :span="12">
              <a-form-item label="目的地城市">
                <a-input
                  v-model:value="filters.city"
                  size="large"
                  placeholder="例如：东京、北京、丹佛"
                />
              </a-form-item>
            </a-col>
            <a-col :span="12">
              <a-form-item label="出行类型">
                <a-select v-model:value="filters.travel_companions" size="large">
                  <a-select-option value="个人旅行">🧍 个人旅行</a-select-option>
                  <a-select-option value="朋友旅行">👫 朋友旅行</a-select-option>
                  <a-select-option value="家庭旅行">👨‍👩‍👧‍👦 家庭旅行</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
          </a-row>

          <a-row :gutter="18">
            <a-col :span="12">
              <a-form-item label="预算档位">
                <a-select v-model:value="filters.budget_level" size="large">
                  <a-select-option value="经济型">🪙 经济型</a-select-option>
                  <a-select-option value="适中">💼 适中</a-select-option>
                  <a-select-option value="品质型">✨ 品质型</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :span="12">
              <a-form-item label="推荐来源">
                <a-select v-model:value="filters.source" size="large">
                  <a-select-option value="local">本地推荐库</a-select-option>
                  <a-select-option value="xiaohongshu">小红书搜索</a-select-option>
                  <a-select-option value="hybrid">混合推荐</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
          </a-row>

          <a-row :gutter="18">
            <a-col :span="24">
              <a-form-item label="旅行偏好">
                <a-select
                  v-model:value="filters.preferences"
                  mode="multiple"
                  size="large"
                  placeholder="请选择旅行偏好"
                  :max-tag-count="2"
                >
                  <a-select-option value="历史文化">🏛️ 历史文化</a-select-option>
                  <a-select-option value="自然风光">🏞️ 自然风光</a-select-option>
                  <a-select-option value="美食">🍜 美食</a-select-option>
                  <a-select-option value="购物">🛍️ 购物</a-select-option>
                  <a-select-option value="艺术">🎨 艺术</a-select-option>
                  <a-select-option value="休闲">☕ 休闲</a-select-option>
                </a-select>
              </a-form-item>
            </a-col>
          </a-row>
        </a-form>

        <div class="filter-note">
          本地推荐库当前收录：北京、上海、丹佛、东京。小红书搜索会复用当前机器上已登录的 `xhs` CLI。
        </div>
      </a-card>

      <a-card class="result-card" :bordered="false">
        <div class="result-toolbar">
          <div>
            <div class="result-title">推荐结果</div>
            <div class="result-message">{{ message }}</div>
          </div>
        </div>

        <a-empty
          v-if="!loading && !places.length"
          :description="message || '输入筛选条件后获取推荐地点'"
        />

        <div v-else-if="loading" class="loading-box">
          {{ loadingMessage(filters.source) }}
        </div>

        <div v-else class="place-grid">
          <a-card
            v-for="place in places"
            :key="place.id"
            class="place-card"
            :class="{ 'place-card-linkable': !!place.source_url }"
            :bordered="false"
            tabindex="0"
            @click="openSource(place)"
            @keydown.enter="openSource(place)"
            @keydown.space.prevent="openSource(place)"
          >
            <div class="place-image-wrap">
              <img
                :src="place.image_url || photos[place.id] || fallbackImage(place.name)"
                :alt="place.name"
                class="place-image"
              />
              <div class="place-chip">{{ chipLabel(place) }}</div>
            </div>

            <div class="place-body">
              <div class="place-top">
                <div>
                  <div class="place-name">{{ place.name }}</div>
                  <div class="place-meta">
                    {{ place.city }} · {{ place.country }} · {{ place.rating }}分
                  </div>
                </div>
              </div>

              <p class="place-desc">{{ place.description }}</p>
              <div class="place-reason">{{ place.reason }}</div>
              <div v-if="place.notes" class="place-notes">{{ place.notes }}</div>

              <div class="place-tags">
                <span v-for="tag in place.tags" :key="`${place.id}-${tag}`" class="place-tag">
                  {{ tag }}
                </span>
              </div>

              <div class="place-footer">
                <span>{{ place.budget_level }} · 适合{{ place.companions.join(" / ") }}</span>
                <a
                  :href="place.source_url"
                  target="_blank"
                  rel="noreferrer"
                  @click.stop
                >
                  来源：{{ place.source_name }}
                </a>
              </div>
            </div>
          </a-card>
        </div>
      </a-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { message as antMessage } from "ant-design-vue";
import { getPlacePhoto, getRecommendedPlaces } from "@/services/api";
import type { RecommendationPlace } from "@/types";

const router = useRouter();
const loading = ref(false);
const message = ref("输入筛选条件后获取推荐地点");
const places = ref<RecommendationPlace[]>([]);
const photos = ref<Record<number, string>>({});

const filters = reactive({
  city: "",
  travel_companions: "个人旅行",
  budget_level: "适中",
  source: "hybrid" as "local" | "xiaohongshu" | "hybrid",
  preferences: [] as string[],
});

const goHome = () => {
  router.push("/");
};

const loadRecommendations = async () => {
  if (!filters.city.trim()) {
    antMessage.warning("请先输入目的地城市");
    return;
  }

  loading.value = true;
  message.value = loadingMessage(filters.source);
  photos.value = {};

  try {
    const response = await getRecommendedPlaces({
      city: filters.city.trim(),
      preferences: filters.preferences,
      budget_level: filters.budget_level,
      travel_companions: filters.travel_companions,
      source: filters.source,
      limit: 8,
    });

    places.value = response.data || [];
    message.value = response.message || "推荐地点已更新";

    await Promise.all(
      places.value.map(async (place) => {
        if (place.image_url) {
          return;
        }
        const photo = await getPlacePhoto(place.name);
        if (photo) {
          photos.value = {
            ...photos.value,
            [place.id]: photo,
          };
        }
      }),
    );
  } catch (error: any) {
    places.value = [];
    message.value = error.message || "获取推荐地点失败";
    antMessage.error(message.value);
  } finally {
    loading.value = false;
  }
};

const loadingMessage = (source: "local" | "xiaohongshu" | "hybrid") => {
  if (source === "local") {
    return "正在筛选本地推荐地点并加载景点图片...";
  }
  if (source === "xiaohongshu") {
    return "正在检索小红书旅行笔记...";
  }
  return "正在混合本地推荐库与小红书旅行笔记...";
};

const chipLabel = (place: RecommendationPlace) => {
  if (place.source_type === "xiaohongshu") {
    return "小红书笔记";
  }
  return place.category;
};

const openSource = (place: RecommendationPlace) => {
  if (!place.source_url) {
    return;
  }
  window.open(place.source_url, "_blank", "noopener,noreferrer");
};

const fallbackImage = (name: string) =>
  `data:image/svg+xml,${encodeURIComponent(`
    <svg xmlns="http://www.w3.org/2000/svg" width="800" height="520">
      <defs>
        <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#f3f4f6" />
          <stop offset="100%" stop-color="#d1d5db" />
        </linearGradient>
      </defs>
      <rect width="100%" height="100%" fill="url(#g)"/>
      <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" font-family="Arial" font-size="34" fill="#4b5563">${name}</text>
    </svg>
  `)}`;

onMounted(() => {
  filters.city = "北京";
  filters.preferences = ["历史文化"];
  void loadRecommendations();
});
</script>

<style scoped>
.recommendation-page {
  min-height: 100vh;
  padding: 36px 24px 64px;
  background:
    radial-gradient(circle at top left, rgba(255, 255, 255, 0.92), transparent 32%),
    linear-gradient(180deg, #fafafa 0%, #f1f3f5 100%);
}

.page-header {
  max-width: 1360px;
  margin: 0 auto 24px;
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: flex-start;
}

.page-eyebrow {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #6b7280;
  text-transform: uppercase;
}

.page-title {
  margin: 8px 0 10px;
  font-size: 42px;
  line-height: 1.05;
  color: #111827;
}

.page-subtitle {
  margin: 0;
  max-width: 760px;
  color: #6b7280;
  line-height: 1.8;
}

.ghost-button {
  border-radius: 12px;
  border-color: #d1d5db;
  color: #374151;
}

.page-layout {
  max-width: 1360px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}

.filter-card,
.result-card,
.place-card {
  border-radius: 24px;
  border: 1px solid rgba(17, 24, 39, 0.06);
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.06);
  background: rgba(255, 255, 255, 0.9);
}

.filter-card {
  position: sticky;
  top: 96px;
  align-self: start;
}

.place-card-linkable {
  cursor: pointer;
}

.place-card-linkable:focus-visible {
  outline: 3px solid rgba(59, 130, 246, 0.35);
  outline-offset: 4px;
}

.filter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  margin-bottom: 18px;
}

.filter-title,
.result-title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.filter-note,
.result-message {
  color: #6b7280;
  line-height: 1.7;
}

.result-toolbar {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px dashed rgba(17, 24, 39, 0.18);
}

.loading-box {
  padding: 18px;
  border: 1px dashed #d1d5db;
  border-radius: 16px;
  background: #f9fafb;
  color: #4b5563;
}

.place-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.place-image-wrap {
  position: relative;
  height: 220px;
  overflow: hidden;
  border-radius: 18px;
}

.place-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.place-chip {
  position: absolute;
  top: 14px;
  left: 14px;
  padding: 7px 10px;
  border-radius: 999px;
  background: rgba(17, 24, 39, 0.9);
  color: #fff;
  font-size: 12px;
}

.place-body {
  margin-top: 16px;
}

.place-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}

.place-name {
  font-size: 20px;
  font-weight: 700;
  color: #111827;
}

.place-meta {
  margin-top: 6px;
  color: #6b7280;
  font-size: 13px;
}

.place-desc {
  margin: 14px 0 12px;
  color: #374151;
  line-height: 1.75;
}

.place-reason {
  padding: 12px 14px;
  border-radius: 14px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  color: #4b5563;
  line-height: 1.7;
}

.place-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.place-tag {
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid #e5e7eb;
  background: #f3f4f6;
  color: #4b5563;
  font-size: 12px;
}

.place-footer {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 16px;
  color: #6b7280;
  font-size: 12px;
}

.place-footer a {
  color: #4b5563;
  text-decoration: none;
}

@media (max-width: 1024px) {
  .page-layout {
    grid-template-columns: 1fr;
  }

  .filter-card {
    position: static;
  }

  .place-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .recommendation-page {
    padding: 24px 12px 40px;
  }

  .page-header {
    flex-direction: column;
  }

  .page-title {
    font-size: 32px;
  }

  .place-footer {
    flex-direction: column;
  }
}
</style>
