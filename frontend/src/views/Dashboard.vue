<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #409eff">
            <el-icon size="30"><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.files }}</div>
            <div class="stat-label">文件总数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #67c23a">
            <el-icon size="30"><ChatDotRound /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.qaPairs }}</div>
            <div class="stat-label">问答对总数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #e6a23c">
            <el-icon size="30"><Cpu /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.tasks }}</div>
            <div class="stat-label">任务总数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6" v-if="userStore.isAdmin">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #f56c6c">
            <el-icon size="30"><User /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.users }}</div>
            <div class="stat-label">用户总数</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>最近任务</span>
          </template>
          <el-table :data="recentTasks" style="width: 100%">
            <el-table-column prop="name" label="任务名称" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="progress" label="进度" width="120">
              <template #default="{ row }">
                <el-progress :percentage="row.progress" />
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card>
          <template #header>
            <span>最近问答对</span>
          </template>
          <el-table :data="recentQAPairs" style="width: 100%">
            <el-table-column prop="question" label="问题" :show-overflow-tooltip="true" />
            <el-table-column prop="rating" label="评分" width="80">
              <template #default="{ row }">
                <el-rate v-model="row.rating" disabled size="small" />
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api'
import { useUserStore } from '@/store/user'

const userStore = useUserStore()

const stats = ref({
  files: 0,
  qaPairs: 0,
  tasks: 0,
  users: 0
})

const recentTasks = ref([])
const recentQAPairs = ref([])

const getStatusType = (status) => {
  const types = {
    pending: 'info',
    running: '',
    completed: 'success',
    paused: 'warning',
    terminated: 'danger',
    failed: 'danger'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    pending: '待处理',
    running: '运行中',
    completed: '已完成',
    paused: '已暂停',
    terminated: '已终止',
    failed: '失败'
  }
  return texts[status] || status
}

const fetchDashboardData = async () => {
  try {
    const [filesRes, qaRes, tasksRes] = await Promise.all([
      api.get('/files/', { params: { limit: 1 } }),
      api.get('/qa-pairs/', { params: { limit: 1 } }),
      api.get('/tasks/', { params: { limit: 5 } })
    ])

    stats.value.files = filesRes.total
    stats.value.qaPairs = qaRes.total
    stats.value.tasks = tasksRes.total
    recentTasks.value = tasksRes.items

    const qaPairsRes = await api.get('/qa-pairs/', { params: { limit: 10 } })
    recentQAPairs.value = qaPairsRes.items

    if (userStore.isAdmin) {
      const usersRes = await api.get('/users/count')
      stats.value.users = usersRes.total
    }
  } catch (error) {
    console.error('Failed to fetch dashboard data:', error)
  }
}

onMounted(() => {
  fetchDashboardData()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 20px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  margin-right: 20px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #333;
}

.stat-label {
  font-size: 14px;
  color: #999;
  margin-top: 5px;
}
</style>
