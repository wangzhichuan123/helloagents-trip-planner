<template>
  <div id="app">
    <a-layout class="app-shell">
      <a-layout-header class="app-header">
        <div class="app-brand">HelloAgents 智能旅行助手</div>
      </a-layout-header>
      <a-layout-content class="app-content">
        <router-view />
      </a-layout-content>
      <a-layout-footer class="app-footer">
        HelloAgents智能旅行助手 ©2025 基于HelloAgents框架
      </a-layout-footer>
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
  padding: 0 32px;
  background: rgba(255, 255, 255, 0.9) !important;
  border-bottom: 1px solid rgba(17, 24, 39, 0.08);
  backdrop-filter: blur(16px);
}

.app-brand {
  font-size: 20px;
  font-weight: 700;
  color: #111827;
  letter-spacing: 0.02em;
}

.app-content {
  padding: 0;
}

.app-footer {
  padding: 20px 24px 28px;
  text-align: center;
  color: #6b7280;
  background: transparent;
  border-top: 1px solid rgba(17, 24, 39, 0.06);
}

@media (max-width: 768px) {
  .app-header {
    padding: 0 20px;
  }

  .app-brand {
    font-size: 17px;
  }
}
</style>
