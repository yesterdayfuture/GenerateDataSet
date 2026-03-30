<template>
  <div class="logs-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>操作日志</span>
          <el-button @click="fetchLogs">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="用户名称">
          <el-input v-model="searchForm.username" placeholder="输入用户名称搜索" clearable @change="fetchLogs" style="width: 150px" />
        </el-form-item>
        <el-form-item label="操作类型">
          <el-select v-model="searchForm.operation_type" clearable placeholder="选择类型" @change="fetchLogs" style="width: 120px">
            <el-option label="创建" value="create" />
            <el-option label="更新" value="update" />
            <el-option label="删除" value="delete" />
            <el-option label="登录" value="login" />
            <el-option label="登出" value="logout" />
            <el-option label="上传" value="upload" />
            <el-option label="下载" value="download" />
            <el-option label="执行" value="execute" />
          </el-select>
        </el-form-item>
        <el-form-item label="资源类型">
          <el-select v-model="searchForm.resource_type" clearable placeholder="选择资源" @change="fetchLogs" style="width: 120px">
            <el-option label="用户" value="user" />
            <el-option label="文件" value="file" />
            <el-option label="角色" value="role" />
            <el-option label="任务" value="task" />
            <el-option label="问答对" value="qa_pair" />
            <el-option label="模型" value="model" />
          </el-select>
        </el-form-item>
        <el-form-item label="操作日期">
          <el-date-picker
            v-model="searchForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            @change="fetchLogs"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="logs" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="operation_type" label="操作类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getOperationType(row.operation_type)" size="small">
              {{ getOperationText(row.operation_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="resource_type" label="资源类型" width="100" />
        <el-table-column prop="description" label="描述" :show-overflow-tooltip="true" />
        <el-table-column prop="ip_address" label="IP地址" width="140" />
        <el-table-column prop="created_at" label="操作时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:currentPage="currentPage"
        v-model:pageSize="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100, 200]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchLogs"
        @current-change="fetchLogs"
        style="margin-top: 20px"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const logs = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(50)
const total = ref(0)

const searchForm = reactive({
  username: '',
  operation_type: '',
  resource_type: '',
  dateRange: []
})

const getOperationType = (type) => {
  const types = {
    create: 'success',
    update: 'warning',
    delete: 'danger',
    login: 'info',
    logout: 'info',
    upload: 'primary',
    download: 'primary',
    execute: 'warning'
  }
  return types[type] || 'info'
}

const getOperationText = (type) => {
  const texts = {
    create: '创建',
    update: '更新',
    delete: '删除',
    login: '登录',
    logout: '登出',
    upload: '上传',
    download: '下载',
    execute: '执行'
  }
  return texts[type] || type
}

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    if (searchForm.username) params.username = searchForm.username
    if (searchForm.operation_type) params.operation_type = searchForm.operation_type
    if (searchForm.resource_type) params.resource_type = searchForm.resource_type
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }

    const res = await api.get('/logs/', { params })
    logs.value = res.items
    total.value = res.total
  } catch (error) {
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.username = ''
  searchForm.operation_type = ''
  searchForm.resource_type = ''
  searchForm.dateRange = []
  fetchLogs()
}

onMounted(() => {
  fetchLogs()
})
</script>

<style scoped>
.logs-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>