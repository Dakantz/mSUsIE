<template>
  <RouterView v-slot="{ Component, route }">
    <!-- Search stays alive so going back keeps its results and loaded pages; keyed so each clipart remounts -->
    <KeepAlive include="Search">
      <component :is="Component" :key="route.path" />
    </KeepAlive>
  </RouterView>
</template>
