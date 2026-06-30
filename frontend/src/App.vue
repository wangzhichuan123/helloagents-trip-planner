<template>
  <div id="app">
    <a-layout class="app-shell">
      <a-layout-header class="app-header">
        <div class="app-brand">
          <span class="brand-mark">旅</span>
          <span class="brand-copy">
            <span class="brand-name">旅绘 TripSketch</span>
            <span class="brand-tagline">小红书灵感 · 地图规划 · AI 行程</span>
          </span>
        </div>
      </a-layout-header>
      <a-layout-content class="app-content">
        <router-view />
      </a-layout-content>
    </a-layout>
  </div>
</template>

<script setup lang="ts">
</script>

<style>
html,
body,
#app {
  min-height: 100%;
}

body {
  margin: 0;
  background: #f5f5f5;
}

#app {
  font-family: 'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', Arial, sans-serif;
  color: #111827;
}

.app-shell {
  min-height: 100vh;
  background:
    radial-gradient(circle at top left, rgba(255, 255, 255, 0.9), transparent 32%),
    linear-gradient(180deg, #fcfcfc 0%, #f3f4f6 100%);
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  min-height: 72px;
  padding: 10px 32px;
  background: rgba(255, 255, 255, 0.9) !important;
  border-bottom: 1px solid rgba(17, 24, 39, 0.08);
  backdrop-filter: blur(16px);
}

.app-brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px 8px 10px;
  border: 2px solid #172033;
  border-radius: 20px 16px 22px 15px;
  background:
    linear-gradient(135deg, rgba(255, 248, 231, 0.94), rgba(255, 250, 240, 0.78)),
    #fffaf0;
  box-shadow: 5px 6px 0 rgba(23, 32, 51, 0.1);
  transform: rotate(-0.3deg);
}

.brand-mark {
  display: inline-flex;
  width: 38px;
  height: 38px;
  align-items: center;
  justify-content: center;
  border: 2px solid #172033;
  border-radius: 50% 45% 52% 46%;
  background: #ffd166;
  color: #172033;
  font-size: 20px;
  font-weight: 800;
  box-shadow: 3px 4px 0 rgba(23, 32, 51, 0.12);
}

.brand-copy {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}

.brand-name {
  font-size: 21px;
  font-weight: 800;
  color: #172033;
  letter-spacing: -0.02em;
}

.brand-tagline {
  margin-top: 4px;
  font-size: 12px;
  font-weight: 600;
  color: #687184;
  letter-spacing: 0.04em;
}

.app-content {
  padding: 0;
}

@media (max-width: 768px) {
  .app-header {
    min-height: 66px;
    padding: 8px 14px;
  }

  .app-brand {
    gap: 9px;
    padding: 7px 12px 7px 8px;
  }

  .brand-mark {
    width: 32px;
    height: 32px;
    font-size: 17px;
  }

  .brand-name {
    font-size: 17px;
  }

  .brand-tagline {
    font-size: 10px;
  }
}
</style>
