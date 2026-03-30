<template>
  <div class="files-container">
    <el-card>
      <template #header>
        <div class="header-actions">
          <span>文件列表</span>
          <el-upload
            :action="'/api/v1/files/'"
            :headers="{ Authorization: `Bearer ${token}` }"
            :show-file-list="false"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
            accept=".txt,.pdf,.docx"
          >
            <el-button type="primary">
              <el-icon><Upload /></el-icon>
              上传文件
            </el-button>
          </el-upload>
        </div>
      </template>

      <el-form inline :model="searchForm">
        <el-form-item label="文件名">
          <el-input v-model="searchForm.filename" placeholder="输入文件名搜索" clearable @change="fetchFiles" style="width: 180px" />
        </el-form-item>
        <el-form-item label="上传日期">
          <el-date-picker
            v-model="searchForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            @change="fetchFiles"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="files" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="original_filename" label="文件名" :show-overflow-tooltip="true" />
        <el-table-column prop="file_type" label="类型" width="100" />
        <el-table-column prop="file_size" label="大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="上传时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="300">
          <template #default="{ row }">
            <el-button size="small" @click="viewFile(row)">查看</el-button>
            <el-button size="small" type="primary" @click="viewContent(row)">内容</el-button>
            <el-button size="small" @click="editFile(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteFile(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchFiles"
        @current-change="fetchFiles"
        style="margin-top: 20px"
      />
    </el-card>

    <el-dialog v-model="showEditDialog" title="编辑文件" width="500px">
      <el-form ref="fileFormRef" :model="fileForm" label-width="80px">
        <el-form-item label="文件名">
          <el-input v-model="fileForm.filename" placeholder="请输入文件名" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveFile">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="contentDialogVisible" title="文件内容" width="80%" top="5vh">
      <div v-if="currentFile">
        <div class="file-meta">
          <el-tag>{{ currentFile.original_filename }}</el-tag>
          <el-tag type="info" style="margin-left: 10px">
            第 {{ contentPage }} / {{ currentFileTotalParagraphs }} 页
          </el-tag>
        </div>
        <el-pagination
          v-model:current-page="contentPage"
          v-model:page-size="contentPageSize"
          :total="currentFileTotalParagraphs * contentPageSize"
          :page-sizes="[50, 100, 200, 500]"
          layout="sizes, prev, pager, next, total"
          @current-change="fetchFileContent"
          @size-change="handleSizeChange"
          style="margin: 10px 0"
        />
        <el-input
          v-model="fileContent"
          type="textarea"
          :rows="20"
          readonly
          placeholder="文件内容..."
        />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const token = localStorage.getItem('token')

const files = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const showEditDialog = ref(false)
const currentFileId = ref(null)
const fileFormRef = ref(null)
const fileForm = ref({
  filename: ''
})

const searchForm = reactive({
  filename: '',
  dateRange: []
})

const contentDialogVisible = ref(false)
const currentFile = ref(null)
const fileContent = ref('')
const contentPage = ref(1)
const contentPageSize = ref(50)
const currentFileTotalParagraphs = ref(0)

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

const fetchFiles = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    if (searchForm.filename) params.filename = searchForm.filename
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    const res = await api.get('/files/', { params })
    files.value = res.items
    total.value = res.total
  } catch (error) {
    ElMessage.error('获取文件列表失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.filename = ''
  searchForm.dateRange = []
  fetchFiles()
}

const handleUploadSuccess = () => {
  ElMessage.success('文件上传成功')
  fetchFiles()
}

const handleUploadError = () => {
  ElMessage.error('文件上传失败')
}

const viewFile = (file) => {
  currentFile.value = file
  ElMessage.info('文件信息: ' + file.original_filename)
}

const editFile = (file) => {
  currentFileId.value = file.id
  fileForm.value.filename = file.original_filename
  showEditDialog.value = true
}

const saveFile = async () => {
  try {
    await api.put(`/files/${currentFileId.value}`, {
      filename: fileForm.value.filename
    })
    ElMessage.success('文件更新成功')
    showEditDialog.value = false
    fetchFiles()
  } catch (error) {
  }
}

const viewContent = async (file) => {
  currentFile.value = file
  contentPage.value = 1
  await fetchFileContent()
  contentDialogVisible.value = true
}

const fetchFileContent = async () => {
  try {
    const res = await api.get(`/files/${currentFile.value.id}/content`, {
      params: {
        page: contentPage.value,
        page_size: contentPageSize.value
      }
    })
    fileContent.value = res.content
    currentFileTotalParagraphs.value = res.total_pages
  } catch (error) {
    ElMessage.error('获取文件内容失败')
  }
}

const handleSizeChange = async (val) => {
  contentPage.value = 1
  await fetchFileContent()
}

const deleteFile = async (file) => {
  try {
    await ElMessageBox.confirm('确定要删除该文件吗？', '提示', {
      type: 'warning'
    })
    await api.delete(`/files/${file.id}`)
    ElMessage.success('删除成功')
    fetchFiles()
  } catch (error) {
    if (error !== 'cancel') {
    }
  }
}

onMounted(() => {
  fetchFiles()
})
</script>

<style scoped>
.files-container {
  padding: 20px;
}

.header-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.file-meta {
  margin-bottom: 10px;
}
</style>
