<template>
  <div class="profile-container">
    <el-card>
      <template #header>
        <span>个人信息</span>
      </template>
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" disabled />
        </el-form-item>

        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>

        <el-form-item label="角色">
          <el-input v-model="form.role" disabled />
        </el-form-item>

        <el-form-item label="状态">
          <el-tag :type="form.is_active ? 'success' : 'danger'">
            {{ form.is_active ? '活跃' : '禁用' }}
          </el-tag>
        </el-form-item>

        <el-form-item label="创建时间">
          <el-input v-model="form.created_at" disabled />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="submitForm" :loading="loading">保存修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span>修改密码</span>
      </template>
      <el-form
        ref="passwordFormRef"
        :model="passwordForm"
        :rules="passwordRules"
        label-width="100px"
      >
        <el-form-item label="新密码" prop="password">
          <el-input v-model="passwordForm.password" type="password" placeholder="请输入新密码" show-password />
        </el-form-item>

        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input v-model="passwordForm.confirmPassword" type="password" placeholder="请确认新密码" show-password />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="submitPasswordForm" :loading="passwordLoading">修改密码</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import api from '@/api'

const userStore = useUserStore()
const formRef = ref(null)
const passwordFormRef = ref(null)
const loading = ref(false)
const passwordLoading = ref(false)

const form = reactive({
  username: '',
  email: '',
  role: '',
  is_active: true,
  created_at: ''
})

const passwordForm = reactive({
  password: '',
  confirmPassword: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ]
}

const passwordRules = {
  password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6个字符', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const fetchProfile = async () => {
  try {
    const userId = userStore.user?.id
    if (!userId) return

    const res = await api.get(`/users/${userId}`)
    form.username = res.username
    form.email = res.email
    form.role = res.role === 'admin' ? '管理员' : '普通用户'
    form.is_active = res.is_active
    form.created_at = new Date(res.created_at).toLocaleString()
  } catch (error) {
    console.error('Failed to fetch profile:', error)
    ElMessage.error('获取个人信息失败')
  }
}

const submitForm = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const userId = userStore.user?.id
        await api.put(`/users/${userId}`, { email: form.email })
        ElMessage.success('个人信息更新成功')
        await userStore.fetchUserInfo()
      } catch (error) {
        console.error('Failed to update profile:', error)
        ElMessage.error(error.response?.data?.detail || '更新失败')
      } finally {
        loading.value = false
      }
    }
  })
}

const submitPasswordForm = async () => {
  if (!passwordFormRef.value) return

  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      passwordLoading.value = true
      try {
        const userId = userStore.user?.id
        await api.put(`/users/${userId}`, { password: passwordForm.password })
        ElMessage.success('密码修改成功')
        passwordForm.password = ''
        passwordForm.confirmPassword = ''
      } catch (error) {
        console.error('Failed to change password:', error)
        ElMessage.error(error.response?.data?.detail || '密码修改失败')
      } finally {
        passwordLoading.value = false
      }
    }
  })
}

onMounted(() => {
  fetchProfile()
})
</script>

<style scoped>
.profile-container {
  max-width: 600px;
}
</style>