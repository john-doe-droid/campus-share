<template>
  <div class="main-page">
    <h1 class="page-title">{{ currentTabLabel }}</h1>

    <section v-if="activeTab === 'rent' || activeTab === 'secondhand'" class="rent-page">
      <div class="category-bar">
        <el-button
          v-for="category in categories"
          :key="category"
          size="small"
          :type="activeCategory === category ? 'primary' : 'default'"
          round
          @click="activeCategory = category"
        >
          {{ category }}
        </el-button>
      </div>

      <div class="search-wrapper">
        <el-input
          v-model="searchKeyword"
          class="search-input"
          :class="{ 'is-error': searchKeywordError }"
          :placeholder="activeTab === 'rent' ? '搜索租赁物品' : '搜索二手物品'"
          clearable
          @input="handleSearchInput"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <p v-if="searchKeywordError" class="field-error">搜索关键词最多 20 个字符</p>
      </div>

      <el-row :gutter="12" class="item-grid">
        <el-col v-for="item in filteredItems" :key="item.id" :xs="12" :sm="12" :md="12">
          <el-card
            class="item-card"
            :class="{ 'is-rented': item.status === 'rented', 'is-sold': item.status === 'sold' }"
            shadow="never"
            @click="openDetail(item)"
          >
            <div class="item-status">
              <el-tag :type="itemStatusType(item)" effect="light" size="small">{{ itemStatusText(item) }}</el-tag>
            </div>

            <div class="item-cover">
              <template v-if="item.image_url">
                <img :src="item.image_url" :alt="item.name" />
              </template>
              <template v-else>
                <div class="item-cover__placeholder">
                  <el-icon class="item-cover__icon"><Picture /></el-icon>
                  <span>暂无图片</span>
                </div>
              </template>
            </div>

            <div class="item-name">{{ item.name }}</div>
            <div class="item-price">{{ priceLabel(item) }}</div>
            <div v-if="item.type === 'rent'" class="item-deposit">押金 {{ item.deposit }} 元</div>
            <div class="item-owner">
              <el-tag type="success" effect="light" size="small">
                {{ item.owner.name }} · 信用分 {{ item.owner.credit_score }}
              </el-tag>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-empty v-if="filteredItems.length === 0" description="暂无物品" />
      <el-pagination
        v-if="totalPages > 1"
        background
        layout="prev, pager, next"
        :total="totalItems"
        :page-size="pageSize"
        v-model:current-page="currentPage"
        @current-change="loadItems(activeTab)"
        style="margin-top: 16px; justify-content: center;"
      />
    </section>

    <section v-else class="mine-page">
      <el-button type="primary" class="publish-button" @click="openPublishDialog">
        发布闲置
      </el-button>

      <el-card class="mine-block" shadow="never">
        <template #header>
          <div class="mine-block__title">个人信息</div>
        </template>
        <div class="mine-info">
          <p>姓名：{{ currentUser?.name || '加载中...' }}</p>
          <p>学号：{{ currentUser?.student_id || '加载中...' }}</p>
          <p>信用分：{{ currentUser?.credit_score ?? 100 }}</p>
        </div>
      </el-card>

      <el-card class="mine-block" shadow="never">
        <template #header>
          <div class="mine-block__title">我的发布</div>
        </template>
        <div v-if="myPublishList.length === 0" class="mine-empty">暂无发布</div>
        <div v-else class="mine-list">
          <div v-for="item in myPublishList" :key="item.id" class="mine-list__item">
            <div>
              <div class="mine-list__name">{{ item.name }}</div>
              <div class="mine-list__meta">
                <el-tag :type="item.type === 'rent' ? 'primary' : 'warning'" effect="light" size="small">
                  {{ item.type === 'rent' ? '租赁' : '二手' }}
                </el-tag>
                <el-tag :type="item.status === 'available' ? 'success' : 'info'" effect="light" size="small">
                  {{ item.status === 'available' ? '已上架' : item.status === 'rented' ? '已出租' : '已售出' }}
                </el-tag>
              </div>
            </div>
            <div class="mine-list__actions">
              <el-button
                v-if="item.type === 'secondhand' && item.status === 'available'"
                size="small"
                type="primary"
                @click="handleMarkSold(item)"
              >
                标记为已售出
              </el-button>
              <el-button
                v-if="item.status === 'available'"
                size="small"
                type="danger"
                @click="handleDeleteItem(item)"
              >
                删除
              </el-button>
            </div>
          </div>
        </div>
      </el-card>

      <el-card class="mine-block" shadow="never">
        <template #header>
          <div class="mine-block__title">我的出租</div>
        </template>
        <div v-if="myRentalAsOwnerList.length === 0" class="mine-empty">暂无出租记录</div>
        <div v-else class="mine-list mine-list--stack">
          <div v-for="rental in myRentalAsOwnerList" :key="rental.id" class="mine-rental-item">
            <div class="mine-list__name">
              {{ rental.item.name }}
              <el-tag :type="rental.item.type === 'rent' ? 'primary' : 'warning'" effect="light" size="small">
                {{ rental.item.type === 'rent' ? '租赁' : '二手' }}
              </el-tag>
            </div>
            <div class="mine-list__meta">
              申请人：{{ rental.borrower.name }} · 信用分 {{ rental.borrower.credit_score }}
            </div>
            <div class="mine-list__meta">{{ formatDate(rental.start_date) }} - {{ formatDate(rental.end_date) }}</div>
            <div class="mine-rental-item__row">
              <el-tag :type="rentalStatusTag(rental.status)" effect="light" size="small">
                {{ rentalStatusText(rental.status) }}
              </el-tag>
            </div>
          </div>
        </div>
      </el-card>

      <el-card class="mine-block" shadow="never">
        <template #header>
          <div class="mine-block__title" style="display: flex; justify-content: space-between; align-items: center;">
            <span>我的租借</span>
            <el-link type="primary" :underline="false" @click="toggleShowAll">
              {{ showAllRentals ? '收起历史记录' : '查看全部记录' }}
            </el-link>
          </div>
        </template>
        <div v-if="myRentalList.length === 0" class="mine-empty">暂无租借申请</div>
        <div v-else class="mine-list mine-list--stack">
          <div v-for="rental in myRentalList" :key="rental.id" class="mine-rental-item">
            <div class="mine-list__name">
              {{ rental.item.name }}
              <el-tag :type="rental.item.type === 'rent' ? 'primary' : 'warning'" effect="light" size="small">
                {{ rental.item.type === 'rent' ? '租赁' : '二手' }}
              </el-tag>
            </div>
            <div class="mine-list__meta">{{ formatDate(rental.start_date) }} - {{ formatDate(rental.end_date) }}</div>
            <div class="mine-rental-item__row">
              <el-tag :type="rentalStatusTag(rental.status)" effect="light" size="small">
                {{ rentalStatusText(rental.status) }}
              </el-tag>
              <template v-if="rental.borrower_id === currentUser?.id">
                <span v-if="rental.status === 'pending'" class="rental-action-text">待对方同意</span>
                <el-button
                  v-else-if="rental.status === 'active'"
                  size="small"
                  type="primary"
                  @click="handleReturn(rental)"
                >
                  归还
                </el-button>
                <el-button
                  v-else-if="rental.status === 'returned' && !rental.hasReviewed"
                  size="small"
                  type="success"
                  @click="openReviewDialog(rental)"
                >
                  评价
                </el-button>
                <span v-else-if="rental.status === 'returned' && rental.hasReviewed" class="rental-action-text is-done">已评价</span>
                <span v-else-if="rental.status === 'rejected'" class="rental-action-text is-rejected">已拒绝</span>
              </template>
            </div>
          </div>
        </div>
      </el-card>

      <el-card class="mine-block" shadow="never">
        <template #header>
          <div class="mine-block__title">收到的申请</div>
        </template>
        <div v-if="receivedRequestList.length === 0" class="mine-empty">暂无申请</div>
        <div v-else class="mine-list mine-list--stack">
          <div v-for="request in receivedRequestList" :key="request.id" class="mine-request-item">
            <div class="mine-request-item__top">
              <div class="mine-list__name">{{ request.item.name }}</div>
              <el-tag :type="rentalStatusTag(request.status)" effect="light" size="small">
                {{ rentalStatusText(request.status) }}
              </el-tag>
            </div>
            <div class="mine-request-item__meta">
              <div>申请人：{{ request.borrower.name }} / {{ request.borrower.student_id }}</div>
              <div>信用分：{{ request.borrower.credit_score }}</div>
              <div>{{ formatDate(request.start_date) }} - {{ formatDate(request.end_date) }}</div>
            </div>
            <div v-if="request.status === 'pending'" class="mine-request-item__actions">
              <el-button size="small" type="success" @click="handleApprove(request)">同意</el-button>
              <el-button size="small" type="danger" @click="handleReject(request)">拒绝</el-button>
            </div>
          </div>
        </div>
      </el-card>
    </section>

    <el-dialog v-model="detailVisible" width="90%" :append-to-body="true" class="detail-dialog" @closed="closeDetailDialog">
      <template #header>
        <div class="dialog-title">物品详情</div>
      </template>

      <div v-if="selectedItem" class="detail-body">
        <div class="detail-cover">
          <template v-if="selectedItem.image_url">
            <img :src="selectedItem.image_url" :alt="selectedItem.name" />
          </template>
          <template v-else>
            <div class="detail-cover__placeholder">
              <el-icon class="detail-cover__icon"><Picture /></el-icon>
              <span>暂无图片</span>
            </div>
          </template>
        </div>

        <div class="detail-meta">
          <div class="detail-name">
            {{ selectedItem.name }}
            <el-tag v-if="selectedItem.type === 'secondhand'" type="warning" effect="light" size="small" class="detail-type-tag">二手</el-tag>
          </div>
          <el-tag type="primary" effect="light" size="small">{{ selectedItem.category }}</el-tag>
          <p class="detail-desc">{{ selectedItem.description || '暂无描述' }}</p>

          <div class="detail-price">
            <template v-if="selectedItem.type === 'rent'">
              <span>租金 {{ selectedItem.price }} 元/天</span>
              <span>押金 {{ selectedItem.deposit }} 元</span>
            </template>
            <template v-else>
              <span>售价 {{ selectedItem.price }} 元</span>
            </template>
          </div>

          <div class="owner-card">
            <div class="owner-card__title">
              {{ selectedItem.type === 'rent' ? '出借人信息' : '卖家信息' }}
              <el-link type="primary" :underline="false" size="small" @click="openUserProfile(selectedItem.owner_id)">查看评价</el-link>
            </div>
            <div class="owner-card__content">
              <span>{{ selectedItem.owner.name }}</span>
              <div style="display: flex; align-items: center; gap: 8px;">
                <el-tag :type="selectedItem.owner.credit_score >= 60 ? 'success' : 'danger'" effect="light">信用分 {{ selectedItem.owner.credit_score }}</el-tag>
                <span v-if="selectedItem.owner.credit_score < 60" class="credit-warning">⚠ 失信用户</span>
              </div>
            </div>
          </div>

          <div class="contact-card">
            <div class="contact-card__title">联系方式</div>
            <div class="contact-card__content">
              <template v-if="showContact">
                <div class="contact-value">{{ selectedItem.contact || '未填写' }}</div>
              </template>
              <el-button
                v-else
                type="primary"
                @click="handleShowContact"
              >
                查看联系方式
              </el-button>
            </div>
          </div>

          <div class="reviews-section">
            <div class="reviews-section__title">出借人评价</div>
            <div v-if="ownerReviews.length === 0" class="reviews-section__empty">暂无评价</div>
            <div v-else class="reviews-list">
              <div v-for="review in displayedOwnerReviews" :key="review.id" class="review-item">
                <div class="review-item__header">
                  <span class="review-item__name">{{ review.reviewer_name }}</span>
                  <el-rate v-model="review.rating" disabled show-score score-template="{value}分" />
                </div>
                <div class="review-item__comment">{{ review.comment || '暂无评论' }}</div>
                <div class="review-item__date">{{ formatDate(review.created_at) }}</div>
              </div>
            </div>
            <el-button
              v-if="ownerReviews.length > 5 && ownerReviewLimit < ownerReviews.length"
              link
              type="primary"
              size="small"
              @click="showAllOwnerReviews"
            >
              查看更多
            </el-button>
          </div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <template v-if="selectedItem">
            <el-button
              v-if="selectedItem.type === 'rent'"
              type="primary"
              class="full-button"
              :disabled="!canApplyRent(selectedItem)"
              @click="openApplyDialog"
            >
              {{ selectedItem.status === 'rented' ? '已出租' : selectedItem.owner_id === currentUser?.id ? '这是你的物品' : '申请租借' }}
            </el-button>
            <el-button
              v-else
              type="primary"
              class="full-button"
              :disabled="selectedItem.owner_id === currentUser?.id"
              @click="handleContactSeller"
            >
              {{ selectedItem.owner_id === currentUser?.id ? '这是你的物品' : '联系卖家' }}
            </el-button>
          </template>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="applyVisible" width="90%" :append-to-body="true" class="apply-dialog">
      <template #header>
        <div class="dialog-title">申请租借</div>
      </template>

      <div v-if="selectedItem" class="apply-summary">
        <p>物品名称：{{ selectedItem.name }}</p>
        <p>租金/天：{{ selectedItem.price }} 元</p>
        <p>押金：{{ selectedItem.deposit }} 元</p>
      </div>

      <el-form :model="applyForm" label-position="top">
        <el-form-item label="开始日期">
          <el-date-picker v-model="applyForm.startDate" type="date" value-format="YYYY-MM-DD" placeholder="选择开始日期" style="width: 100%" :disabled-date="disabledStartDate" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="applyForm.endDate" type="date" value-format="YYYY-MM-DD" placeholder="选择结束日期" style="width: 100%" :disabled-date="disabledEndDate" />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="applyVisible = false">取消</el-button>
          <el-button type="primary" @click="submitApply">确认申请</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="reviewVisible" width="90%" :append-to-body="true" class="review-dialog">
      <template #header>
        <div class="dialog-title">评价本次租借</div>
      </template>

      <div v-if="selectedRental" class="review-summary">
        <p>物品名称：{{ selectedRental.item.name }}</p>
        <p>被评价人：{{ selectedRental.item.owner.name }}</p>
      </div>

      <el-form :model="reviewForm" label-position="top">
        <el-form-item label="评分">
          <el-rate v-model="reviewForm.rating" :max="5" show-score />
        </el-form-item>
        <el-form-item label="评价内容（可选）">
          <el-input v-model="reviewForm.comment" type="textarea" :rows="3" placeholder="请输入评价内容" />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="reviewVisible = false">取消</el-button>
          <el-button type="primary" @click="submitReview">提交评价</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="userProfileVisible" width="90%" :append-to-body="true" class="user-profile-dialog" @closed="userProfileVisible = false">
      <template #header>
        <div class="dialog-title">用户主页</div>
      </template>

      <div v-if="selectedUser" class="user-profile">
        <div class="user-profile__header">
          <div class="user-profile__name">{{ selectedUser.name }}</div>
          <el-tag type="success" effect="light">信用分 {{ selectedUser.credit_score }}</el-tag>
        </div>
        <div class="user-profile__meta">注册时间：{{ formatDate(selectedUser.created_at) }}</div>

        <div class="user-profile__section">
          <div class="user-profile__section-title">Ta 的评价</div>
          <div v-if="userProfileReviews.length === 0" class="reviews-section__empty">暂无评价</div>
          <div v-else class="reviews-list">
            <div v-for="review in displayedUserProfileReviews" :key="review.id" class="review-item">
              <div class="review-item__header">
                <span class="review-item__name">{{ review.reviewer_name }}</span>
                <el-rate v-model="review.rating" disabled show-score score-template="{value}分" />
              </div>
              <div class="review-item__comment">{{ review.comment || '暂无评论' }}</div>
              <div class="review-item__date">{{ formatDate(review.created_at) }}</div>
            </div>
          </div>
          <el-button
            v-if="userProfileReviews.length > 5 && userProfileReviewLimit < userProfileReviews.length"
            link
            type="primary"
            size="small"
            @click="showAllUserProfileReviews"
          >
            查看更多
          </el-button>
        </div>

        <div class="user-profile__section">
          <div class="user-profile__section-title">Ta 正在发布</div>
          <div v-if="userProfileItems.length === 0" class="reviews-section__empty">暂无在售物品</div>
          <div v-else class="user-profile__items">
            <div v-for="item in userProfileItems" :key="item.id" class="user-profile__item" @click="openItemFromProfile(item)">
              <div class="user-profile__item-name">{{ item.name }}</div>
              <div class="user-profile__item-meta">
                <el-tag :type="item.type === 'rent' ? 'primary' : 'warning'" effect="light" size="small">{{ item.type === 'rent' ? '租赁' : '二手' }}</el-tag>
                <span>{{ priceLabel(item) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>

    <el-dialog v-model="publishVisible" width="90%" :append-to-body="true" class="publish-dialog">
      <template #header>
        <div class="dialog-title">发布闲置</div>
      </template>

      <el-form ref="publishFormRef" :model="publishForm" :rules="publishRules" label-position="top">
        <el-form-item label="物品类型">
          <el-radio-group v-model="publishForm.itemType">
            <el-radio label="rent">租赁</el-radio>
            <el-radio label="secondhand">二手</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="物品名称" prop="name">
          <el-input v-model="publishForm.name" placeholder="请输入物品名称" />
        </el-form-item>

        <el-form-item label="分类" prop="category">
          <el-select v-model="publishForm.category" placeholder="请选择分类" style="width: 100%">
            <el-option v-for="category in publishCategories" :key="category" :label="category" :value="category" />
          </el-select>
        </el-form-item>

        <el-form-item label="描述" prop="description">
          <el-input v-model="publishForm.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>

        <el-form-item :label="publishForm.itemType === 'rent' ? '租金/天' : '售价'" prop="price">
          <el-input-number v-model="publishForm.price" :min="0" :step="1" controls-position="right" style="width: 100%" />
        </el-form-item>

        <el-form-item v-if="publishForm.itemType === 'rent'" label="押金" prop="deposit">
          <el-input-number v-model="publishForm.deposit" :min="0" :step="1" controls-position="right" style="width: 100%" />
        </el-form-item>

        <el-form-item label="联系方式" prop="contact">
          <el-input v-model="publishForm.contact" placeholder="填写微信/QQ号，方便对方联系你" maxlength="100" show-word-limit />
        </el-form-item>

        <el-form-item label="图片上传">
          <el-upload
            v-if="!publishForm.image_url"
            class="publish-upload"
            action="/api/upload/"
            :headers="uploadHeaders"
            accept=".jpg,.jpeg,.png"
            :limit="1"
            :before-upload="beforeImageUpload"
            :on-success="handleImageUploadSuccess"
            :on-error="handleImageUploadError"
            :on-remove="handleImageRemove"
            :show-file-list="true"
            auto-upload
          >
            <el-button type="primary">选择图片</el-button>
            <template #tip>
              <div class="upload-tip">仅支持 jpg/png，大小不超过 5MB</div>
            </template>
          </el-upload>
          <div v-else class="upload-preview">
            <img :src="publishForm.image_url" alt="预览" />
            <el-button type="danger" link size="small" @click="handleImageRemove">删除重新上传</el-button>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="publishVisible = false">取消</el-button>
          <el-button type="primary" @click="handlePublish">发布</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, inject, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Picture, Search } from '@element-plus/icons-vue'
import request from '@/utils/request'

const activeTab = inject('activeTab', ref('rent'))
const currentUser = inject('currentUser', ref(null))
const refreshCurrentUser = inject('refreshCurrentUser', () => {})

const activeCategory = ref('全部')
const searchKeyword = ref('')
const itemList = ref([])
const totalItems = ref(0)
const totalPages = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)
const myItemList = ref([])
const detailVisible = ref(false)
const selectedItem = ref(null)
const applyVisible = ref(false)
const applyForm = reactive({
  startDate: null,
  endDate: null,
})
const myRentalList = ref([])
const ownerRequestList = ref([])
const myRentalAsOwnerList = computed(() => ownerRequestList.value)
const receivedRequestList = computed(() => ownerRequestList.value)
const publishVisible = ref(false)
const publishFormRef = ref()
const publishForm = reactive({
  itemType: 'rent',
  name: '',
  category: '',
  description: '',
  price: 0,
  deposit: 0,
  image_url: '',
  contact: '',
})

const reviewVisible = ref(false)
const selectedRental = ref(null)
const reviewForm = reactive({
  rating: 5,
  comment: '',
})

const ownerReviews = ref([])
const ownerReviewLimit = ref(5)

const showContact = ref(false)
const showAllRentals = ref(false)

const userProfileVisible = ref(false)
const selectedUser = ref(null)
const userProfileReviews = ref([])
const userProfileItems = ref([])
const userProfileReviewLimit = ref(5)

const categories = ['全部', '计算器', '教材', '实验服', '正装', '摄影器材', '运动器材']
const publishCategories = ['计算器', '教材', '实验服', '正装', '摄影器材', '运动器材', '桌游', '露营装备']

const tabLabels = {
  rent: '租赁',
  secondhand: '二手',
  mine: '我的',
}

const currentTabLabel = computed(() => tabLabels[activeTab.value] || '租赁')

// 防抖工具函数，避免输入过程中频繁请求接口
function debounce(fn, delay) {
  let timer = null
  return (...args) => {
    if (timer) clearTimeout(timer)
    timer = window.setTimeout(() => fn(...args), delay)
  }
}

const searchKeywordError = computed(() => searchKeyword.value.length >= 20)

// 列表数据完全由后端根据 category/keyword 返回，前端不再做二次过滤
const filteredItems = computed(() => itemList.value)

function handleSearchInput(value) {
  if (value.length > 20) {
    searchKeyword.value = value.slice(0, 20)
    ElMessage.warning('搜索关键词最多 20 个字符')
  }
}

const displayedOwnerReviews = computed(() => ownerReviews.value.slice(0, ownerReviewLimit.value))

const myPublishList = computed(() => myItemList.value)

const publishRules = computed(() => ({
  name: [{ required: true, message: '请输入物品名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  price: [{ required: true, message: publishForm.itemType === 'rent' ? '请输入租金' : '请输入售价', trigger: 'change' }],
  deposit: publishForm.itemType === 'rent' ? [{ required: true, message: '请输入押金', trigger: 'change' }] : [],
  contact: [{ required: true, message: '请填写联系方式（微信/QQ）', trigger: 'blur' }, { min: 2, message: '至少 2 个字符', trigger: 'blur' }],
}))

// 使用 HttpOnly Cookie 认证，上传组件无需手动设置 Authorization header
const uploadHeaders = computed(() => ({}))

function beforeImageUpload(rawFile) {
  if (!currentUser.value) {
    ElMessage.error('请先登录后再上传图片')
    return false
  }
  const allowedTypes = ['image/jpeg', 'image/png']
  const isAllowedType = allowedTypes.includes(rawFile.type)
  const isLt5M = rawFile.size / 1024 / 1024 <= 5

  if (!isAllowedType) {
    ElMessage.error('仅支持 jpg/png 格式')
    return false
  }
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过 5MB')
    return false
  }
  return true
}

function handleImageUploadSuccess(response) {
  publishForm.image_url = response.url
  ElMessage.success('图片上传成功')
}

function handleImageUploadError(error) {
  let detail = '图片上传失败'
  try {
    const parsed = JSON.parse(error?.message || '{}')
    detail = parsed.detail || detail
  } catch {
    // 解析失败时使用默认文案
  }
  ElMessage.error(detail)
}

function handleImageRemove() {
  publishForm.image_url = ''
}

async function loadItems(itemType) {
  try {
    const params = new URLSearchParams()
    params.append('type', itemType)
    params.append('page', String(currentPage.value))
    params.append('page_size', String(pageSize.value))
    if (activeCategory.value && activeCategory.value !== '全部') {
      params.append('category', activeCategory.value)
    }
    if (searchKeyword.value.trim()) {
      params.append('keyword', searchKeyword.value.trim())
    }
    const response = await request.get(`/api/items/?${params.toString()}`)
    const data = response.data
    itemList.value = data.items
    totalItems.value = data.total
    totalPages.value = data.total_pages
  } catch (error) {
    ElMessage.error('加载物品列表失败')
    itemList.value = []
    totalItems.value = 0
    totalPages.value = 0
  }
}

async function loadMyItems() {
  if (!currentUser.value?.id) return  // 用户信息还没加载好时直接返回
  try {
    const response = await request.get(`/api/items/?type=all&owner_id=${currentUser.value.id}`)
    myItemList.value = response.data
  } catch (error) {
    ElMessage.error('加载我的发布失败')
    myItemList.value = []
  }
}

function reloadCurrentItems() {
  if (activeTab.value === 'rent' || activeTab.value === 'secondhand') {
    loadItems(activeTab.value)
  }
}

async function loadMyRentals() {
  try {
    const params = showAllRentals.value ? '?show_all=true' : ''
    const response = await request.get(`/api/rentals/my${params}`)
    myRentalList.value = response.data
  } catch (error) {
    ElMessage.error('加载我的租借失败')
    myRentalList.value = []
  }
}

function toggleShowAll() {
  showAllRentals.value = !showAllRentals.value
  loadMyRentals()
}

async function loadOwnerRequests() {
  try {
    const response = await request.get('/api/rentals/requests')
    ownerRequestList.value = response.data
  } catch (error) {
    ElMessage.error('加载收到的申请失败')
    ownerRequestList.value = []
  }
}

function openDetail(item) {
  selectedItem.value = item
  ownerReviews.value = []
  ownerReviewLimit.value = 5
  showFullPhone.value = false
  if (item?.owner_id) {
    loadOwnerReviews(item.owner_id)
  }
  detailVisible.value = true
}

async function loadOwnerReviews(ownerId) {
  try {
    const response = await request.get(`/api/reviews/user/${ownerId}`)
    ownerReviews.value = response.data || []
  } catch (error) {
    ElMessage.error('加载评价失败')
    ownerReviews.value = []
  }
}

function showAllOwnerReviews() {
  ownerReviewLimit.value = ownerReviews.value.length
}

async function openUserProfile(userId) {
  selectedUser.value = null
  userProfileReviews.value = []
  userProfileItems.value = []
  userProfileReviewLimit.value = 5
  userProfileVisible.value = true
  await Promise.all([loadUserProfile(userId), loadUserProfileItems(userId), loadUserProfileReviews(userId)])
}

async function loadUserProfile(userId) {
  try {
    const response = await request.get(`/api/users/${userId}`)
    selectedUser.value = response.data
  } catch (error) {
    ElMessage.error('加载用户信息失败')
    selectedUser.value = null
  }
}

async function loadUserProfileReviews(userId) {
  try {
    const response = await request.get(`/api/reviews/user/${userId}`)
    userProfileReviews.value = response.data || []
  } catch (error) {
    ElMessage.error('加载用户评价失败')
    userProfileReviews.value = []
  }
}

async function loadUserProfileItems(userId) {
  try {
    const response = await request.get(`/api/items/?type=all&owner_id=${userId}`)
    userProfileItems.value = response.data.filter((item) => item.status === 'available')
  } catch (error) {
    ElMessage.error('加载用户物品失败')
    userProfileItems.value = []
  }
}

const displayedUserProfileReviews = computed(() => userProfileReviews.value.slice(0, userProfileReviewLimit.value))

function showAllUserProfileReviews() {
  userProfileReviewLimit.value = userProfileReviews.value.length
}

function openItemFromProfile(item) {
  userProfileVisible.value = false
  openDetail(item)
}

function canApplyRent(item) {
  if (!item) return false
  if (item.status !== 'available') return false
  return item.owner_id !== currentUser.value?.id
}

function openApplyDialog() {
  if (!selectedItem.value || !canApplyRent(selectedItem.value)) return
  applyForm.startDate = null
  applyForm.endDate = null
  applyVisible.value = true
}

function closeDetailDialog() {
  applyVisible.value = false
  showContact.value = false
}

function openPublishDialog() {
  resetPublishForm()
  publishVisible.value = true
}

function resetPublishForm() {
  publishFormRef.value?.resetFields?.()
  publishForm.itemType = 'rent'
  publishForm.name = ''
  publishForm.category = ''
  publishForm.description = ''
  publishForm.price = 0
  publishForm.deposit = 0
  publishForm.image_url = ''
  publishForm.contact = ''
}

function handleContactSeller() {
  if (!selectedItem.value) return
  handleShowContact()
}

function handleShowContact() {
  if (!currentUser.value) {
    ElMessage.error('请先登录后查看联系方式')
    return
  }
  showContact.value = true
}

async function handleMarkSold(item) {
  if (item.status === 'sold') {
    ElMessage.warning('该物品已售出')
    return
  }
  try {
    await request.put(`/api/items/${item.id}`, { status: 'sold' })
    ElMessage.success('已标记为已售出')
    await loadMyItems()
    await reloadCurrentItems()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '操作失败')
  }
}

async function handleDeleteItem(item) {
  try {
    await ElMessageBox.confirm('确定要删除这个物品吗？此操作不可恢复。', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await request.delete(`/api/items/${item.id}`)
    ElMessage.success('删除成功')
    await loadMyItems()
    await reloadCurrentItems()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error?.response?.data?.detail || '删除失败')
    }
  }
}

// 格式化当前时区偏移，例如 +08:00
const todayStart = computed(() => new Date(new Date().setHours(0, 0, 0, 0)))

function disabledStartDate(date) {
  return date <= todayStart.value
}

function disabledEndDate(date) {
  if (!applyForm.startDate) return date <= todayStart.value
  const start = new Date(`${applyForm.startDate}T00:00:00`)
  return date < start
}

function formatTimezoneOffset(date) {
  const offset = -date.getTimezoneOffset()
  const sign = offset >= 0 ? '+' : '-'
  const hours = String(Math.floor(Math.abs(offset) / 60)).padStart(2, '0')
  const minutes = String(Math.abs(offset) % 60).padStart(2, '0')
  return `${sign}${hours}:${minutes}`
}

function toIsoDate(value) {
  if (!value) return ''
  const date = typeof value === 'string' ? new Date(`${value}T00:00:00`) : new Date(value)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const offset = formatTimezoneOffset(date)
  return `${year}-${month}-${day}T00:00:00${offset}`
}

function rentalStatusTag(status) {
  if (status === 'pending') return 'warning'
  if (status === 'active') return 'success'
  if (status === 'returned') return 'info'
  if (status === 'rejected') return 'danger'
  return 'info'
}

function rentalStatusText(status) {
  if (status === 'pending') return '待处理'
  if (status === 'active') return '租借中'
  if (status === 'returned') return '已归还'
  if (status === 'rejected') return '已拒绝'
  return status
}

function itemStatusText(item) {
  if (item.type === 'rent') {
    return item.status === 'available' ? '可租借' : '已出租'
  }
  return item.status === 'available' ? '在售' : '已售出'
}

function itemStatusType(item) {
  if (item.type === 'rent') {
    return item.status === 'available' ? 'success' : 'info'
  }
  return item.status === 'available' ? 'success' : 'info'
}

function priceLabel(item) {
  if (item.type === 'rent') {
    return `${item.price} 元/天`
  }
  return `售价 ${item.price} 元`
}

function formatDate(value) {
  if (!value) return ''
  // 兼容后端 ISO 8601 字符串，统一按本地日期展示，避免时区偏移导致日期少一天
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value).slice(0, 10)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

async function submitApply() {
  if (!selectedItem.value) return
  if (!applyForm.startDate || !applyForm.endDate) {
    ElMessage.error('请选择起止日期')
    return
  }

  try {
    await request.post('/api/rentals/', {
      item_id: selectedItem.value.id,
      start_date: toIsoDate(applyForm.startDate),
      end_date: toIsoDate(applyForm.endDate),
    })
    applyVisible.value = false
    detailVisible.value = false
    ElMessage.success('申请已提交')
    await reloadCurrentItems()
    await loadMyRentals()
    await loadReceivedRequests()
    await loadMyItems()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '申请失败')
  }
}

async function handleApprove(rental) {
  try {
    await request.put(`/api/rentals/${rental.id}/approve`)
    ElMessage.success('已同意租借')
    await reloadCurrentItems()
    await loadMyRentals()
    await loadReceivedRequests()
    await loadMyItems()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '操作失败')
  }
}

async function handleReject(rental) {
  try {
    await request.put(`/api/rentals/${rental.id}/reject`)
    ElMessage.success('已拒绝租借')
    await reloadCurrentItems()
    await loadMyRentals()
    await loadReceivedRequests()
    await loadMyItems()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '操作失败')
  }
}

async function handlePublish() {
  try {
    await publishFormRef.value?.validate?.()
  } catch {
    return
  }

  try {
    await request.post('/api/items/', {
      name: publishForm.name,
      category: publishForm.category,
      type: publishForm.itemType,
      description: publishForm.description,
      price: publishForm.price,
      deposit: publishForm.itemType === 'rent' ? publishForm.deposit : 0,
      image_url: publishForm.image_url,
      contact: publishForm.contact,
    })
    publishVisible.value = false
    ElMessage.success('发布成功')
    resetPublishForm()
    await reloadCurrentItems()
    await loadReceivedRequests()
    await loadMyItems()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '发布失败')
  }
}

async function handleReturn(rental) {
  try {
    await request.put(`/api/rentals/${rental.id}/return`)
    ElMessage.success('归还成功，物品已重新上架')
    await reloadCurrentItems()
    await loadMyRentals()
    await loadReceivedRequests()
    await loadMyItems()
    await refreshCurrentUser()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '归还失败')
  }
}

function openReviewDialog(rental) {
  selectedRental.value = rental
  reviewForm.rating = 5
  reviewForm.comment = ''
  reviewVisible.value = true
}

async function submitReview() {
  if (!selectedRental.value) return
  if (!reviewForm.rating || reviewForm.rating < 1 || reviewForm.rating > 5) {
    ElMessage.error('请选择 1-5 星评分')
    return
  }

  const revieweeId =
    selectedRental.value.borrower_id === currentUser.value?.id
      ? selectedRental.value.item.owner_id
      : selectedRental.value.borrower_id

  try {
    await request.post('/api/reviews/', {
      rental_id: selectedRental.value.id,
      reviewee_id: revieweeId,
      rating: reviewForm.rating,
      comment: reviewForm.comment,
    })
    reviewVisible.value = false
    ElMessage.success('评价成功')
    await loadMyRentals()
    await refreshCurrentUser()
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '评价失败')
  }
}

watch(activeTab, (value) => {
  if (value === 'rent' || value === 'secondhand') {
    currentPage.value = 1
    loadItems(value)
  } else if (value === 'mine') {
    loadMyRentals()
    loadOwnerRequests()
    loadMyItems()
    refreshCurrentUser()
  }
})

// 分类或搜索词变化时，防抖请求后端接口刷新列表
watch(
  [activeCategory, searchKeyword],
  debounce(() => {
    if (activeTab.value === 'rent' || activeTab.value === 'secondhand') {
      currentPage.value = 1
      loadItems(activeTab.value)
    }
  }, 300),
)

onMounted(() => {
  loadItems(activeTab.value === 'secondhand' ? 'secondhand' : 'rent')
  loadMyRentals()
  loadOwnerRequests()
  loadMyItems()
})
</script>

<style scoped>
.main-page {
  width: 100%;
  max-width: 560px;
  margin: 0 auto;
  box-sizing: border-box;
}

.page-title {
  margin: 0 0 20px;
  font-size: 24px;
  font-weight: 700;
  color: #303133;
}

.content-card {
  background: #fff;
  color: #303133;
  font-size: 16px;
  line-height: 1.8;
}

.rent-page {
  display: grid;
  gap: 16px;
}

.category-bar {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.search-wrapper {
  width: 100%;
}

.search-input.is-error :deep(.el-input__wrapper) {
  box-shadow: 0 0 0 1px #f56c6c inset;
}

.field-error {
  margin: 6px 0 0;
  font-size: 12px;
  color: #f56c6c;
}

.search-input {
  width: 100%;
}

.publish-upload {
  width: 100%;
}

.upload-tip {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}

.upload-preview {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.upload-preview img {
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid #f0f0f0;
}

.item-grid {
  width: 100%;
}

.item-card {
  border: 1px solid #f0f0f0;
  border-radius: 12px;
  cursor: pointer;
}

.item-card.is-rented,
.item-card.is-sold {
  opacity: 0.6;
}

.item-status {
  display: flex;
  justify-content: flex-start;
  margin-bottom: 8px;
}

.item-cover,
.detail-cover {
  width: 100%;
  aspect-ratio: 1 / 1;
  border-radius: 10px;
  overflow: hidden;
  background: #f5f7fa;
  margin-bottom: 10px;
}

.item-cover img,
.detail-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.item-cover__placeholder,
.detail-cover__placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #909399;
  font-size: 14px;
}

.item-cover__icon,
.detail-cover__icon {
  font-size: 28px;
}

.item-name {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.item-price {
  color: #409eff;
  font-size: 14px;
}

.item-deposit {
  color: #909399;
  font-size: 12px;
}

.item-owner {
  margin-top: 8px;
}

.mine-page {
  display: grid;
  gap: 16px;
}

.publish-button {
  width: 100%;
}

.mine-block {
  padding: 14px;
  border: 1px solid #f0f0f0;
  border-radius: 12px;
  background: #fff;
}

.mine-block__title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 8px;
}

.mine-empty {
  color: #909399;
  font-size: 14px;
}

.mine-info {
  display: grid;
  gap: 4px;
  color: #303133;
}

.mine-list {
  display: grid;
  gap: 10px;
}

.mine-list--stack {
  gap: 12px;
}

.mine-list__item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 8px 0;
}

.mine-list__actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.mine-list__name {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.mine-list__meta {
  margin-top: 4px;
  color: #909399;
  font-size: 12px;
}

.mine-rental-item,
.mine-request-item {
  padding: 10px 0;
  border-bottom: 1px solid #f5f5f5;
}

.mine-request-item:last-child,
.mine-rental-item:last-child {
  border-bottom: 0;
}

.mine-request-item__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.mine-request-item__meta {
  display: grid;
  gap: 4px;
  margin-top: 8px;
  color: #606266;
  font-size: 13px;
}

.mine-request-item__actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

.dialog-title {
  font-size: 18px;
  font-weight: 600;
}

.detail-body {
  display: grid;
  gap: 12px;
}

.detail-name {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.detail-type-tag {
  flex-shrink: 0;
}

.detail-desc {
  margin: 12px 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.7;
}

.detail-price {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
}

.owner-card {
  margin-top: 14px;
  padding: 12px;
  border-radius: 10px;
  background: #f8faff;
}

.owner-card__title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.contact-card {
  margin-top: 14px;
  padding: 12px;
  border-radius: 10px;
  background: #f8faff;
}

.contact-card__title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
}

.contact-card__content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.contact-value {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  letter-spacing: 1px;
  margin-bottom: 8px;
}

.credit-warning {
  font-size: 13px;
  font-weight: 600;
  color: #F56C6C;
}

.owner-card__content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: #303133;
}

.dialog-footer {
  display: flex;
  justify-content: center;
}

.full-button {
  width: 100%;
}

.apply-summary,
.review-summary {
  display: grid;
  gap: 4px;
  margin-bottom: 14px;
  color: #303133;
}

.mine-rental-item__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 8px;
}

.rental-action-text {
  font-size: 13px;
  color: #606266;
}

.rental-action-text.is-done {
  color: #67c23a;
}

.rental-action-text.is-rejected {
  color: #f56c6c;
}

.reviews-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}

.reviews-section__title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 10px;
}

.reviews-section__empty {
  color: #909399;
  font-size: 14px;
  padding: 8px 0;
}

.reviews-list {
  display: grid;
  gap: 12px;
}

.review-item {
  padding: 12px;
  background: #f8faff;
  border-radius: 10px;
}

.review-item__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.review-item__name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.review-item__comment {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin-bottom: 6px;
  word-break: break-all;
}

.review-item__date {
  font-size: 12px;
  color: #909399;
}

.detail-dialog :deep(.el-dialog__body),
.apply-dialog :deep(.el-dialog__body),
.publish-dialog :deep(.el-dialog__body),
.review-dialog :deep(.el-dialog__body),
.user-profile-dialog :deep(.el-dialog__body) {
  padding-top: 8px;
}

.detail-dialog :deep(.el-dialog),
.apply-dialog :deep(.el-dialog),
.publish-dialog :deep(.el-dialog),
.review-dialog :deep(.el-dialog),
.user-profile-dialog :deep(.el-dialog) {
  width: 90vw;
  max-width: 500px;
}

.user-profile {
  display: grid;
  gap: 16px;
}

.user-profile__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.user-profile__name {
  font-size: 18px;
  font-weight: 700;
  color: #303133;
}

.user-profile__meta {
  font-size: 13px;
  color: #909399;
}

.user-profile__section {
  padding-top: 14px;
  border-top: 1px solid #f0f0f0;
}

.user-profile__section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 10px;
}

.user-profile__items {
  display: grid;
  gap: 10px;
}

.user-profile__item {
  padding: 12px;
  background: #f8faff;
  border-radius: 10px;
  cursor: pointer;
}

.user-profile__item-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
}

.user-profile__item-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #409eff;
  font-size: 13px;
}

@media (max-width: 480px) {
  .main-page {
    padding-bottom: 8px;
  }

  .page-title {
    font-size: 22px;
  }

  .owner-card__content {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
