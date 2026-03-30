<template>
  <div class="qa-pairs-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>问答对列表</span>
          <div>
            <el-button type="danger" @click="batchDelete" :disabled="selectedQAPairs.length === 0">
              <el-icon><Delete /></el-icon>
              批量删除{{ selectedQAPairs.length > 0 ? ` (${selectedQAPairs.length})` : '' }}
            </el-button>
            <el-button type="warning" @click="showScoreDialog = true" :disabled="selectedQAPairs.length === 0">
              <el-icon><Star /></el-icon>
              批量评分{{ selectedQAPairs.length > 0 ? ` (${selectedQAPairs.length})` : '' }}
            </el-button>
            <el-button type="success" @click="exportSelected" :disabled="selectedQAPairs.length === 0">
              <el-icon><Download /></el-icon>
              导出选中{{ selectedQAPairs.length > 0 ? ` (${selectedQAPairs.length})` : '' }}
            </el-button>
            <el-button type="primary" @click="showExportDialog = true">
              <el-icon><Download /></el-icon>
              导出
            </el-button>
          </div>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="来源文件">
          <el-select v-model="searchForm.file_id" clearable placeholder="选择文件" @change="fetchQAPairs" style="width: 150px" filterable>
            <el-option v-for="file in files" :key="file.id" :label="file.original_filename" :value="file.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="searchForm.role_id" clearable placeholder="选择角色" @change="fetchQAPairs" style="width: 150px">
            <el-option v-for="role in roles" :key="role.id" :label="role.name" :value="role.id" />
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
            @change="fetchQAPairs"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item label="评分">
          <el-input-number v-model="searchForm.min_rating" :min="1" :max="5" placeholder="最低" @change="fetchQAPairs" />
          <span style="margin: 0 10px">-</span>
          <el-input-number v-model="searchForm.max_rating" :min="1" :max="5" placeholder="最高" @change="fetchQAPairs" />
        </el-form-item>
        <el-form-item label="任务名称">
          <el-select
            v-model="searchForm.task_name"
            placeholder="选择或输入任务"
            filterable
            allow-create
            default-first-option
            clearable
            @change="fetchQAPairs"
            style="width: 200px"
          >
            <el-option v-for="task in taskOptions" :key="task.id" :label="task.name" :value="task.name" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="qaPairs" v-loading="loading" style="width: 100%" @selection-change="handleSelectionChange" ref="tableRef" row-key="id">
        <el-table-column type="selection" width="55" reserve-selection />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="question" label="问题" :show-overflow-tooltip="true" />
        <el-table-column prop="answer" label="答案" :show-overflow-tooltip="true" />
        <el-table-column prop="role_id" label="角色" width="120">
          <template #default="{ row }">
            {{ getRoleName(row.role_id) }}
          </template>
        </el-table-column>
        <el-table-column prop="rating" label="评分" width="150">
          <template #default="{ row }">
            <el-rate v-model="row.rating" @change="updateRating(row)" allow-half />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
            <el-button size="small" type="primary" @click="editQAPair(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteQAPair(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:currentPage="currentPage"
        v-model:pageSize="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchQAPairs"
        @current-change="fetchQAPairs"
        style="margin-top: 20px"
      />
    </el-card>

    <el-dialog v-model="showDetailDialog" title="问答对详情" width="600px">
      <div v-if="currentQAPair">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="问题">{{ currentQAPair.question }}</el-descriptions-item>
          <el-descriptions-item label="答案">{{ currentQAPair.answer }}</el-descriptions-item>
          <el-descriptions-item v-if="currentQAPair.chain_of_thought" label="思维链">
            {{ currentQAPair.chain_of_thought }}
          </el-descriptions-item>
          <el-descriptions-item label="来源段落">{{ currentQAPair.source_paragraph || 'N/A' }}</el-descriptions-item>
          <el-descriptions-item label="角色">{{ getRoleName(currentQAPair.role_id) }}</el-descriptions-item>
          <el-descriptions-item label="评分">
            <el-rate v-model="currentQAPair.rating" @change="updateRating(currentQAPair)" allow-half />
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <el-dialog v-model="showEditDialog" title="编辑问答对" width="700px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="问题">
          <el-input v-model="editForm.question" type="textarea" :rows="4" />
        </el-form-item>
        <el-form-item label="答案">
          <el-input v-model="editForm.answer" type="textarea" :rows="6" />
        </el-form-item>
        <el-form-item label="评分">
          <el-rate v-model="editForm.rating" allow-half />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEdit" :loading="submitting">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showExportDialog" title="导出问答对" width="500px">
      <el-form :model="exportForm" label-width="120px">
        <el-form-item label="导出格式">
          <el-select v-model="exportForm.export_format">
            <el-option label="CSV" value="csv" />
            <el-option label="JSON" value="json" />
            <el-option label="JSONL" value="jsonl" />
          </el-select>
        </el-form-item>
        <el-form-item label="包含思维链">
          <el-switch v-model="exportForm.include_chain_of_thought" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showExportDialog = false">取消</el-button>
        <el-button type="primary" @click="exportQAPairs">导出</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showScoreDialog" title="批量评分" width="500px">
      <el-form :model="scoreForm" label-width="120px">
        <el-form-item label="选择模型">
          <el-select v-model="scoreForm.model_id" placeholder="请选择评分模型" style="width: 100%">
            <el-option v-for="model in models" :key="model.id" :label="model.name" :value="model.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="待评分数量">
          <span>{{ selectedQAPairs.length }} 个问答对</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showScoreDialog = false">取消</el-button>
        <el-button type="primary" @click="batchScore" :loading="scoreLoading">开始评分</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const qaPairs = ref([])
const roles = ref([])
const files = ref([])
const models = ref([])
const tasks = ref([])
const taskOptions = computed(() => tasks.value)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const selectedQAPairs = ref([])
const showScoreDialog = ref(false)
const scoreLoading = ref(false)
const tableRef = ref(null)

const showDetailDialog = ref(false)
const showEditDialog = ref(false)
const showExportDialog = ref(false)
const currentQAPair = ref(null)
const submitting = ref(false)

const editForm = reactive({
  question: '',
  answer: '',
  rating: 0
})

const scoreForm = reactive({
  model_id: null
})

const searchForm = reactive({
  task_name: '',
  file_id: null,
  role_id: null,
  dateRange: [],
  min_rating: null,
  max_rating: null
})

const exportForm = reactive({
  export_format: 'json',
  include_chain_of_thought: false
})

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const getRoleName = (roleId) => {
  const role = roles.value.find(r => r.id === roleId)
  return role ? role.name : 'Unknown'
}

const fetchQAPairs = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    if (searchForm.task_name) params.task_name = searchForm.task_name
    if (searchForm.file_id) params.file_id = searchForm.file_id
    if (searchForm.role_id) params.role_id = searchForm.role_id
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    if (searchForm.min_rating) params.min_rating = searchForm.min_rating
    if (searchForm.max_rating) params.max_rating = searchForm.max_rating

    const res = await api.get('/qa-pairs/', { params })
    qaPairs.value = res.items
    total.value = res.total
  } catch (error) {
    ElMessage.error('获取问答对列表失败')
  } finally {
    loading.value = false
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

const fetchFiles = async () => {
  try {
    const res = await api.get('/files/', { params: { limit: 1000 } })
    files.value = res.items
  } catch (error) {
    console.error('Failed to fetch files:', error)
  }
}

const viewDetail = (qaPair) => {
  currentQAPair.value = { ...qaPair }
  showDetailDialog.value = true
}

const editQAPair = (qaPair) => {
  editForm.question = qaPair.question
  editForm.answer = qaPair.answer
  editForm.rating = qaPair.rating
  currentQAPair.value = qaPair
  showEditDialog.value = true
}

const saveEdit = async () => {
  if (!editForm.question.trim() || !editForm.answer.trim()) {
    ElMessage.warning('问题和答案不能为空')
    return
  }
  submitting.value = true
  try {
    await api.put(`/qa-pairs/${currentQAPair.value.id}`, {
      question: editForm.question,
      answer: editForm.answer,
      rating: editForm.rating
    })
    ElMessage.success('问答对已更新')
    showEditDialog.value = false
    fetchQAPairs()
  } catch (error) {
  } finally {
    submitting.value = false
  }
}

const updateRating = async (qaPair) => {
  try {
    await api.put(`/qa-pairs/${qaPair.id}`, { rating: qaPair.rating })
    ElMessage.success('评分已更新')
  } catch (error) {
  }
}

const deleteQAPair = async (qaPair) => {
  try {
    await ElMessageBox.confirm('确定要删除该问答对吗？', '提示', { type: 'warning' })
    await api.delete(`/qa-pairs/${qaPair.id}`)
    ElMessage.success('删除成功')
    fetchQAPairs()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const handleSelectionChange = (selection) => {
  selectedQAPairs.value = selection
}

const batchDelete = async () => {
  if (selectedQAPairs.value.length === 0) {
    ElMessage.warning('请选择要删除的问答对')
    return
  }
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedQAPairs.value.length} 个问答对吗？`, '提示', { type: 'warning' })
    const qaIds = selectedQAPairs.value.map(qa => qa.id)
    await api.post('/qa-pairs/batch-delete', qaIds)
    ElMessage.success('批量删除成功')
    selectedQAPairs.value = []
    fetchQAPairs()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const exportSelected = async () => {
  if (selectedQAPairs.value.length === 0) {
    ElMessage.warning('请选择要导出的问答对')
    return
  }
  try {
    const qaIds = selectedQAPairs.value.map(qa => qa.id)
    const res = await api.post('/qa-pairs/export', {
      qa_ids: qaIds,
      export_format: exportForm.export_format,
      include_chain_of_thought: exportForm.include_chain_of_thought
    })

    const blob = new Blob([res.data], { type: res.content_type })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = res.filename
    link.click()
    window.URL.revokeObjectURL(url)

    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const resetSearch = () => {
  searchForm.task_name = ''
  searchForm.file_id = null
  searchForm.role_id = null
  searchForm.dateRange = []
  searchForm.min_rating = null
  searchForm.max_rating = null
  fetchQAPairs()
}

const exportQAPairs = async () => {
  try {
    const res = await api.post('/qa-pairs/export', {
      export_format: exportForm.export_format,
      include_chain_of_thought: exportForm.include_chain_of_thought
    })

    const blob = new Blob([res.data], { type: res.content_type })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = res.filename
    link.click()
    window.URL.revokeObjectURL(url)

    ElMessage.success('导出成功')
    showExportDialog.value = false
  } catch (error) {
  }
}

onMounted(() => {
  fetchQAPairs()
  fetchRoles()
  fetchFiles()
  fetchModels()
  fetchTasks()
})

const fetchTasks = async () => {
  try {
    const res = await api.get('/tasks/', { params: { limit: 1000 } })
    tasks.value = res.items
  } catch (error) {
    console.error('Failed to fetch tasks:', error)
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

const batchScore = async () => {
  if (!scoreForm.model_id) {
    ElMessage.warning('请选择评分模型')
    return
  }
  if (selectedQAPairs.value.length === 0) {
    ElMessage.warning('请选择要评分的问答对')
    return
  }
  scoreLoading.value = true
  try {
    const qaIds = selectedQAPairs.value.map(qa => qa.id)
    const res = await api.post('/qa-pairs/batch-score', {
      qa_ids: qaIds,
      model_id: scoreForm.model_id
    })
    ElMessage.success(res.message)
    showScoreDialog.value = false
    fetchQAPairs()
  } catch (error) {
    ElMessage.error('批量评分失败')
  } finally {
    scoreLoading.value = false
  }
}
</script>

<style scoped>
.qa-pairs-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
