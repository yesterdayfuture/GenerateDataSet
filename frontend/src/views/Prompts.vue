<template>
  <div class="prompts-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>提示词模板列表</span>
          <el-button type="primary" @click="showCreateDialog = true">
            <el-icon><Plus /></el-icon>
            添加模板
          </el-button>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="模板名称">
          <el-input v-model="searchForm.name" placeholder="输入模板名称搜索" clearable @change="fetchPrompts" style="width: 200px" />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="prompts" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="模板名称" width="150" />
        <el-table-column prop="description" label="描述" :show-overflow-tooltip="true" />
        <el-table-column prop="is_default" label="默认" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.is_default" type="success" size="small">是</el-tag>
            <span v-else>否</span>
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
            <el-button size="small" @click="editPrompt(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deletePrompt(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:currentPage="currentPage"
        v-model:pageSize="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchPrompts"
        @current-change="fetchPrompts"
        style="margin-top: 20px"
      />
    </el-card>

    <el-dialog v-model="showCreateDialog" :title="isEdit ? '编辑模板' : '添加模板'" width="600px">
      <el-form :model="form" label-width="120px" ref="formRef">
        <el-form-item label="模板名称" required>
          <el-input v-model="form.name" placeholder="请输入模板名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入模板描述" />
        </el-form-item>
        <el-form-item label="系统提示词" required>
          <el-input v-model="form.system_prompt" type="textarea" :rows="4" placeholder="请输入系统提示词，支持占位符: {role_name}, {role_description}" />
        </el-form-item>
        <el-form-item label="用户提示词" required>
          <el-input v-model="form.user_prompt_template" type="textarea" :rows="6" placeholder="请输入用户提示词模板，支持占位符: {paragraph}, {role_name}, {role_description}, {include_cot}" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="form.is_default" />
        </el-form-item>
        <el-form-item label="启用状态">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeDialog">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showDetailDialog" title="模板详情" width="600px">
      <el-descriptions :column="1" border v-if="currentPrompt">
        <el-descriptions-item label="模板名称">{{ currentPrompt.name }}</el-descriptions-item>
        <el-descriptions-item label="描述">{{ currentPrompt.description || '无' }}</el-descriptions-item>
        <el-descriptions-item label="默认模板">{{ currentPrompt.is_default ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="启用状态">{{ currentPrompt.is_active ? '启用' : '禁用' }}</el-descriptions-item>
        <el-descriptions-item label="系统提示词">
          <pre style="white-space: pre-wrap; word-break: break-all;">{{ currentPrompt.system_prompt }}</pre>
        </el-descriptions-item>
        <el-descriptions-item label="用户提示词模板">
          <pre style="white-space: pre-wrap; word-break: break-all;">{{ currentPrompt.user_prompt_template }}</pre>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(currentPrompt.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ formatDate(currentPrompt.updated_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const prompts = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchForm = reactive({
  name: ''
})

const showCreateDialog = ref(false)
const showDetailDialog = ref(false)
const isEdit = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const currentPrompt = ref(null)

const form = reactive({
  name: '',
  description: '',
  system_prompt: '',
  user_prompt_template: '',
  is_default: false,
  is_active: true
})

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const fetchPrompts = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    if (searchForm.name) params.name = searchForm.name

    const res = await api.get('/prompts/', { params })
    prompts.value = res.items
    total.value = res.total
  } catch (error) {
    ElMessage.error('获取提示词模板列表失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.name = ''
  currentPage.value = 1
  fetchPrompts()
}

const closeDialog = () => {
  showCreateDialog.value = false
  isEdit.value = false
  Object.assign(form, {
    name: '',
    description: '',
    system_prompt: '',
    user_prompt_template: '',
    is_default: false,
    is_active: true
  })
}

const submitForm = async () => {
  if (!form.name || !form.system_prompt || !form.user_prompt_template) {
    ElMessage.warning('请填写必填项')
    return
  }

  submitting.value = true
  try {
    if (isEdit.value) {
      await api.put(`/prompts/${currentPrompt.value.id}`, form)
      ElMessage.success('更新成功')
    } else {
      await api.post('/prompts/', form)
      ElMessage.success('创建成功')
    }
    closeDialog()
    fetchPrompts()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '操作失败')
  } finally {
    submitting.value = false
  }
}

const editPrompt = (row) => {
  isEdit.value = true
  currentPrompt.value = row
  Object.assign(form, {
    name: row.name,
    description: row.description,
    system_prompt: row.system_prompt,
    user_prompt_template: row.user_prompt_template,
    is_default: row.is_default,
    is_active: row.is_active
  })
  showCreateDialog.value = true
}

const viewDetail = (row) => {
  currentPrompt.value = row
  showDetailDialog.value = true
}

const deletePrompt = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该提示词模板吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await api.delete(`/prompts/${row.id}`)
    ElMessage.success('删除成功')
    fetchPrompts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  fetchPrompts()
})
</script>

<style scoped>
.prompts-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>