<template>
  <div class="models-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>模型配置</span>
          <div v-if="userStore.isAdmin">
            <el-button type="danger" @click="batchDeleteModels" :disabled="selectedModels.length === 0">
              批量删除
            </el-button>
            <el-button type="primary" @click="showCreateDialog = true">
              <el-icon><Plus /></el-icon>
              添加模型
            </el-button>
          </div>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="模型名称">
          <el-input v-model="searchForm.name" placeholder="输入模型名称搜索" clearable @change="fetchModels" style="width: 150px" />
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
            @change="fetchModels"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="models" v-loading="loading" style="width: 100%" @selection-change="handleSelectionChange">
        <el-table-column v-if="userStore.isAdmin" type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="模型名称" />
        <el-table-column prop="description" label="描述" :show-overflow-tooltip="true" />
        <el-table-column prop="model_name" label="模型类型" width="120" />
        <el-table-column prop="temperature" label="温度" width="80" />
        <el-table-column prop="max_tokens" label="最大Token" width="100" />
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="userStore.isAdmin" label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editModel(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteModel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showCreateDialog" :title="isEdit ? '编辑模型' : '添加模型'" width="500px">
      <el-form ref="modelFormRef" :model="modelForm" :rules="modelRules" label-width="100px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="modelForm.name" placeholder="请输入模型名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="modelForm.description" type="textarea" :rows="2" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="API类型" prop="model_type">
          <el-select v-model="modelForm.model_type" style="width: 100%">
            <el-option label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="API Key" prop="api_key">
          <el-input v-model="modelForm.api_key" type="password" show-password placeholder="请输入API Key" />
        </el-form-item>
        <el-form-item label="Base URL" prop="base_url">
          <el-input v-model="modelForm.base_url" placeholder="如: https://api.openai.com/v1" />
        </el-form-item>
        <el-form-item label="模型名称" prop="model_name">
          <el-input v-model="modelForm.model_name" placeholder="如: gpt-4, gpt-3.5-turbo" />
        </el-form-item>
        <el-form-item label="温度" prop="temperature">
          <el-slider v-model="modelForm.temperature" :min="0" :max="2" :step="0.1" show-input />
        </el-form-item>
        <el-form-item label="最大Token" prop="max_tokens">
          <el-input-number v-model="modelForm.max_tokens" :min="100" :max="4000" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="modelForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeDialog">取消</el-button>
        <el-button type="primary" @click="saveModel">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import { useUserStore } from '@/store/user'

const userStore = useUserStore()

const models = ref([])
const loading = ref(false)
const selectedModels = ref([])
const showCreateDialog = ref(false)
const isEdit = ref(false)
const currentModelId = ref(null)

const searchForm = reactive({
  name: '',
  dateRange: []
})

const modelFormRef = ref(null)
const modelForm = reactive({
  name: '',
  description: '',
  model_type: 'openai',
  api_key: '',
  base_url: 'https://api.openai.com/v1',
  model_name: 'gpt-4',
  temperature: 0.7,
  max_tokens: 2000,
  is_active: true
})

const modelRules = {
  name: [{ required: true, message: '请输入模型名称', trigger: 'blur' }],
  api_key: [{ required: true, message: '请输入API Key', trigger: 'blur' }],
  model_name: [{ required: true, message: '请输入模型名称', trigger: 'blur' }]
}

const fetchModels = async () => {
  loading.value = true
  try {
    const params = { limit: 1000 }
    if (searchForm.name) params.name = searchForm.name
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    const res = await api.get('/models/', { params })
    models.value = res.items
  } catch (error) {
    ElMessage.error('获取模型列表失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.name = ''
  searchForm.dateRange = []
  fetchModels()
}

const handleSelectionChange = (selection) => {
  selectedModels.value = selection
}

const batchDeleteModels = async () => {
  if (selectedModels.value.length === 0) {
    ElMessage.warning('请选择要删除的模型')
    return
  }
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedModels.value.length} 个模型吗？`, '提示', { type: 'warning' })
    await api.post('/models/batch-delete', { model_ids: selectedModels.value.map(m => m.id) })
    ElMessage.success('批量删除成功')
    fetchModels()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const editModel = (model) => {
  isEdit.value = true
  currentModelId.value = model.id
  modelForm.name = model.name
  modelForm.description = model.description || ''
  modelForm.model_type = model.model_type
  modelForm.api_key = model.api_key || ''
  modelForm.base_url = model.base_url || 'https://api.openai.com/v1'
  modelForm.model_name = model.model_name
  modelForm.temperature = model.temperature
  modelForm.max_tokens = model.max_tokens
  modelForm.is_active = model.is_active
  showCreateDialog.value = true
}

const closeDialog = () => {
  showCreateDialog.value = false
  isEdit.value = false
  currentModelId.value = null
  modelFormRef.value.resetFields()
}

const saveModel = async () => {
  const valid = await modelFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    if (isEdit.value) {
      await api.put(`/models/${currentModelId.value}`, modelForm)
      ElMessage.success('模型更新成功')
    } else {
      await api.post('/models/', modelForm)
      ElMessage.success('模型创建成功')
    }
    closeDialog()
    fetchModels()
  } catch (error) {
  }
}

const deleteModel = async (model) => {
  try {
    await ElMessageBox.confirm('确定要删除该模型吗？', '提示', { type: 'warning' })
    await api.delete(`/models/${model.id}`)
    ElMessage.success('删除成功')
    fetchModels()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

onMounted(() => {
  fetchModels()
})
</script>

<style scoped>
.models-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>