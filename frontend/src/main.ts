import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import {
  Affix,
  BackTop,
  Button,
  Card,
  Checkbox,
  Col,
  Collapse,
  DatePicker,
  Divider,
  Dropdown,
  Empty,
  Form,
  Input,
  Layout,
  List,
  Menu,
  Progress,
  Row,
  Select,
  Space,
} from 'ant-design-vue'
import 'ant-design-vue/dist/reset.css'
import './styles/handdrawn.css'
import App from './App.vue'

const Home = () => import('./views/Home.vue')
const Result = () => import('./views/Result.vue')
const Recommendation = () => import('./views/Recommendation.vue')

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: Home
    },
    {
      path: '/result',
      name: 'Result',
      component: Result
    },
    {
      path: '/recommendations',
      name: 'Recommendation',
      component: Recommendation
    }
  ]
})

const app = createApp(App)
const antComponents = [
  Affix,
  BackTop,
  Button,
  Card,
  Checkbox,
  Col,
  Collapse,
  DatePicker,
  Divider,
  Dropdown,
  Empty,
  Form,
  Input,
  Layout,
  List,
  Menu,
  Progress,
  Row,
  Select,
  Space,
]

app.use(router)
antComponents.forEach((component: any) => {
  app.use(component)
})

app.mount('#app')
