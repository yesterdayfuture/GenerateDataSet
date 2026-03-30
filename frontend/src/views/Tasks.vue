<template>
  <div class="tasks-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>任务列表</span>
          <el-button type="primary" @click="showCreateDialog = true">
            <el-icon><Plus /></el-icon>
            创建任务
          </el-button>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="任务名称">
          <el-input v-model="searchForm.name" placeholder="输入任务名称搜索" clearable @change="fetchTasks" style="width: 180px" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" clearable placeholder="选择状态" @change="fetchTasks" style="width: 120px">
            <el-option label="待处理" value="pending" />
            <el-option label="运行中" value="running" />
            <el-option label="已完成" value="completed" />
            <el-option label="已暂停" value="paused" />
            <el-option label="已终止" value="terminated" />
            <el-option label="失败" value="failed" />
          </el-select>
        </el-form-item>
        <el-form-item label="创建日期">
          <el-date-picker
            v-model="searchForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            @change="fetchTasks"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="tasks" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="任务名称" :show-overflow-tooltip="true" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="progress" label="进度" width="150">
          <template #default="{ row }">
            <el-progress :percentage="row.progress" :status="getProgressStatus(row)" />
          </template>
        </el-table-column>
        <el-table-column prop="generate_chain_of_thought" label="思维链" width="100">
          <template #default="{ row }">
            <el-tag :type="row.generate_chain_of_thought ? 'success' : 'info'" size="small">
              {{ row.generate_chain_of_thought ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="320">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending' || row.status === 'paused' || row.status === 'failed' || row.status === 'terminated'" size="small" type="success" @click="startTask(row)">
              启动
            </el-button>
            <el-button v-if="row.status === 'running'" size="small" type="warning" @click="pauseTask(row)">
              暂停
            </el-button>
            <el-button v-if="row.status === 'paused'" size="small" type="success" @click="resumeTask(row)">
              恢复
            </el-button>
            <el-button v-if="row.status === 'running' || row.status === 'paused'" size="small" type="danger" @click="terminateTask(row)">
              终止
            </el-button>
            <el-button v-if="row.status !== 'running'" size="small" @click="editTask(row)">编辑</el-button>
            <el-button v-if="row.status === 'terminated' || row.status === 'completed' || row.status === 'failed'" size="small" type="danger" @click="deleteTask(row)">删除</el-button>
            <el-button size="small" @click="viewLog(row)">日志</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:currentPage="currentPage"
        v-model:pageSize="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchTasks"
        @current-change="fetchTasks"
        style="margin-top: 20px"
      />
    </el-card>

    <el-dialog v-model="showCreateDialog" :title="isEdit ? '编辑任务' : '创建任务'" width="500px">
      <el-form ref="taskFormRef" :model="taskForm" :rules="taskRules" label-width="100px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="taskForm.name" placeholder="请输入任务名称" />
        </el-form-item>
        <el-form-item label="选择文件" prop="file_id">
          <el-select v-model="taskForm.file_id" placeholder="请选择文件" filterable :disabled="isEdit" style="width: 100%">
            <el-option v-for="file in files" :key="file.id" :label="file.original_filename" :value="file.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="生成角色" prop="role_ids">
          <el-select v-model="taskForm.role_ids" multiple placeholder="请选择角色" filterable :disabled="isEdit" style="width: 100%">
            <el-option v-for="role in roles" :key="role.id" :label="role.name" :value="role.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择模型" prop="model_id">
          <el-select v-model="taskForm.model_id" placeholder="请选择模型" filterable :disabled="isEdit" style="width: 100%">
            <el-option v-for="model in models" :key="model.id" :label="model.name" :value="model.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="提示词模板">
          <el-select v-model="taskForm.prompt_template_id" placeholder="不选择则使用默认提示词" clearable filterable :disabled="isEdit" style="width: 100%">
            <el-option v-for="prompt in prompts" :key="prompt.id" :label="prompt.name" :value="prompt.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="生成思维链">
          <el-switch v-model="taskForm.generate_chain_of_thought" :disabled="isEdit" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeDialog">取消</el-button>
        <el-button type="primary" @click="saveTask">{{ isEdit ? '保存' : '创建' }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showLogDialog" title="任务日志" width="80%">
      <pre class="log-content">{{ taskLog }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const tasks = ref([])
const files = ref([])
const roles = ref([])
const models = ref([])
const prompts = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const showCreateDialog = ref(false)
const isEdit = ref(false)
const currentTaskId = ref(null)
const showLogDialog = ref(false)
const taskLog = ref('')

const searchForm = reactive({
  name: '',
  status: '',
  dateRange: []
})

const taskFormRef = ref(null)
const taskForm = reactive({
  name: '',
  file_id: null,
  role_ids: [],
  model_id: null,
  prompt_template_id: null,
  generate_chain_of_thought: false
})

const taskRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  file_id: [{ required: true, message: '请选择文件', trigger: 'change' }],
  role_ids: [{ required: true, message: '请选择角色', trigger: 'change' }],
  model_id: [{ required: true, message: '请选择模型', trigger: 'change' }]
}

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

const getProgressStatus = (task) => {
  if (task.status === 'completed') return 'success'
  if (task.status === 'failed' || task.status === 'terminated') return 'exception'
  return undefined
}

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const fetchTasks = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    if (searchForm.name) params.name = searchForm.name
    if (searchForm.status) params.status_filter = searchForm.status
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    const res = await api.get('/tasks/', { params })
    tasks.value = res.items
    total.value = res.total
  } catch (error) {
    ElMessage.error('获取任务列表失败')
  } finally {
    loading.value = false
  }
}

const fetchFiles = async () => {
  try {
    const res = await api.get('/files/', { params: { limit: 1000 } })
    files.value = res.items
  } catch (error) {
    console.error('Failed to fetch files:', error)
  }
}

const fetchRoles = async () => {
  try {
    const res = await api.get('/roles/', { params: { limit: 1000 } })
    roles.value = res.items
  } catch (error) {
    console.error('Failed to fetch roles:', error)
  }
}

const fetchModels = async () => {
  try {
    const res = await api.get('/models/', { params: { limit: 1000 } })
    models.value = res.items
  } catch (error) {
    console.error('Failed to fetch models:', error)
  }
}

const fetchPrompts = async () => {
  try {
    const res = await api.get('/prompts/', { params: { limit: 1000 } })
    prompts.value = res.items
  } catch (error) {
    console.error('Failed to fetch prompts:', error)
  }
}

const editTask = (task) => {
  isEdit.value = true
  currentTaskId.value = task.id
  taskForm.name = task.name
  taskForm.file_id = task.file_id
  taskForm.model_id = task.model_id
  taskForm.prompt_template_id = task.prompt_template_id
  taskForm.generate_chain_of_thought = task.generate_chain_of_thought
  try {
    taskForm.role_ids = task.role_ids ? JSON.parse(task.role_ids) : []
  } catch {
    taskForm.role_ids = []
  }
  showCreateDialog.value = true
}

const closeDialog = () => {
  showCreateDialog.value = false
  isEdit.value = false
  currentTaskId.value = null
  taskFormRef.value.resetFields()
}

const resetSearch = () => {
  searchForm.name = ''
  searchForm.status = ''
  searchForm.dateRange = []
  fetchTasks()
}

const saveTask = async () => {
  const valid = await taskFormRef.value.validate().catch(() => false)
  if (!valid) return

  if (isEdit.value) {
    try {
      await api.put(`/tasks/${currentTaskId.value}`, {
        name: taskForm.name,
        file_id: taskForm.file_id,
        model_id: taskForm.model_id,
        role_ids: taskForm.role_ids,
        generate_chain_of_thought: taskForm.generate_chain_of_thought
      })
      ElMessage.success('任务更新成功')
      closeDialog()
      fetchTasks()
    } catch (error) {
      ElMessage.error('任务更新失败')
    }
  } else {
    createTask()
  }
}

const createTask = async () => {
  const valid = await taskFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    await api.post('/tasks/', taskForm)
    ElMessage.success('任务创建成功')
    closeDialog()
    fetchTasks()
  } catch (error) {
  }
}

const startTask = async (task) => {
  try {
    await api.post(`/tasks/${task.id}/start`)
    ElMessage.success('任务已启动')
    fetchTasks()
  } catch (error) {
  }
}

const pauseTask = async (task) => {
  try {
    await api.post(`/tasks/${task.id}/pause`)
    ElMessage.success('任务已暂停')
    fetchTasks()
  } catch (error) {
  }
}

const resumeTask = async (task) => {
  try {
    await api.post(`/tasks/${task.id}/resume`)
    ElMessage.success('任务已恢复')
    fetchTasks()
  } catch (error) {
  }
}

const terminateTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要终止该任务吗？', '提示', { type: 'warning' })
    await api.post(`/tasks/${task.id}/terminate`)
    ElMessage.success('任务已终止')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const deleteTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要删除该任务吗？', '提示', { type: 'warning' })
    await api.delete(`/tasks/${task.id}`)
    ElMessage.success('删除成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const viewLog = async (task) => {
  try {
    const res = await api.get(`/tasks/${task.id}/log`)
    taskLog.value = res.log || '暂无日志'
    showLogDialog.value = true
  } catch (error) {
    ElMessage.error('获取日志失败')
  }
}

onMounted(() => {
  fetchTasks()
  fetchFiles()
  fetchRoles()
  fetchModels()
  fetchPrompts()
})
</script>

<style scoped>
.tasks-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.log-content {
  background-color: #1e1e1e;
  color: #d4d4d4;
  padding: 20px;
  border-radius: 4px;
  max-height: 500px;
  overflow-y: auto;
  font-family: 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-wrap: break-word;
}
</style>
