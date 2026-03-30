<template>
  <div class="roles-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>角色列表</span>
          <div v-if="userStore.isAdmin">
            <el-button type="danger" @click="batchDeleteRoles" :disabled="selectedRoles.length === 0">
              批量删除
            </el-button>
            <el-button type="primary" @click="showCreateDialog = true">
              <el-icon><Plus /></el-icon>
              创建角色
            </el-button>
          </div>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="角色名称">
          <el-input v-model="searchForm.name" placeholder="输入角色名称搜索" clearable @change="fetchRoles" style="width: 150px" />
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
            @change="fetchRoles"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="roles" v-loading="loading" style="width: 100%" @selection-change="handleSelectionChange">
        <el-table-column v-if="userStore.isAdmin" type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="角色名称" />
        <el-table-column prop="description" label="描述" :show-overflow-tooltip="true" />
        <el-table-column prop="is_preset" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_preset ? 'success' : 'info'" size="small">
              {{ row.is_preset ? '预设' : '自定义' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column v-if="userStore.isAdmin" label="操作" width="150">
          <template #default="{ row }">
            <el-button v-if="!row.is_preset" size="small" @click="editRole(row)">编辑</el-button>
            <el-button v-if="!row.is_preset" size="small" type="danger" @click="deleteRole(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showCreateDialog" :title="isEdit ? '编辑角色' : '创建角色'" width="500px">
      <el-form ref="roleFormRef" :model="roleForm" :rules="roleRules" label-width="100px">
        <el-form-item label="角色名称" prop="name">
          <el-input v-model="roleForm.name" placeholder="请输入角色名称" :disabled="isEdit && isPreset" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="roleForm.description" type="textarea" :rows="3" placeholder="请输入角色描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeDialog">取消</el-button>
        <el-button type="primary" @click="saveRole">保存</el-button>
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

const roles = ref([])
const loading = ref(false)
const selectedRoles = ref([])
const showCreateDialog = ref(false)
const isEdit = ref(false)
const currentRoleId = ref(null)
const isPreset = ref(false)

const searchForm = reactive({
  name: '',
  dateRange: []
})

const roleFormRef = ref(null)
const roleForm = reactive({
  name: '',
  description: ''
})

const roleRules = {
  name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
  description: [{ required: true, message: '请输入角色描述', trigger: 'blur' }]
}

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const fetchRoles = async () => {
  loading.value = true
  try {
    const params = { limit: 1000 }
    if (searchForm.name) params.name = searchForm.name
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    const res = await api.get('/roles/', { params })
    roles.value = res.items
  } catch (error) {
    ElMessage.error('获取角色列表失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.name = ''
  searchForm.dateRange = []
  fetchRoles()
}

const handleSelectionChange = (selection) => {
  selectedRoles.value = selection
}

const batchDeleteRoles = async () => {
  const nonPresetRoles = selectedRoles.value.filter(r => !r.is_preset)
  if (nonPresetRoles.length === 0) {
    ElMessage.warning('请选择自定义角色（预设角色不能删除）')
    return
  }
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${nonPresetRoles.length} 个角色吗？`, '提示', { type: 'warning' })
    await api.post('/roles/batch-delete', { role_ids: nonPresetRoles.map(r => r.id) })
    ElMessage.success('批量删除成功')
    fetchRoles()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

const editRole = (role) => {
  isEdit.value = true
  currentRoleId.value = role.id
  isPreset.value = role.is_preset
  roleForm.name = role.name
  roleForm.description = role.description || ''
  showCreateDialog.value = true
}

const closeDialog = () => {
  showCreateDialog.value = false
  isEdit.value = false
  currentRoleId.value = null
  isPreset.value = false
  roleFormRef.value.resetFields()
}

const saveRole = async () => {
  const valid = await roleFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    if (isEdit.value) {
      await api.put(`/roles/${currentRoleId.value}`, {
        name: roleForm.name,
        description: roleForm.description
      })
      ElMessage.success('角色更新成功')
    } else {
      await api.post('/roles/', {
        name: roleForm.name,
        description: roleForm.description
      })
      ElMessage.success('角色创建成功')
    }
    closeDialog()
    fetchRoles()
  } catch (error) {
  }
}

const deleteRole = async (role) => {
  try {
    await ElMessageBox.confirm('确定要删除该角色吗？', '提示', { type: 'warning' })
    await api.delete(`/roles/${role.id}`)
    ElMessage.success('删除成功')
    fetchRoles()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

onMounted(() => {
  fetchRoles()
})
</script>

<style scoped>
.roles-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>