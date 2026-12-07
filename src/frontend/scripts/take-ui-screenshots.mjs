// 桌面端验收截图：按 #42 验收要求在三个分辨率下截取主要页面。
// 前置：数据库/后端(8000)/前端(5173) 均已启动且已执行 python -m app.seed。
// 在 src/frontend/ 目录运行：node scripts/take-ui-screenshots.mjs
import puppeteer from 'puppeteer-core'
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const BASE = 'http://localhost:5173'
const OUT = fileURLToPath(new URL('../../../docs/前端设计/桌面端验收截图', import.meta.url))
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
mkdirSync(OUT, { recursive: true })

async function login(page, username, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle0' })
  await page.type('#username', username)
  await page.type('#password', password)
  await Promise.all([
    page.waitForNavigation({ waitUntil: 'networkidle0' }),
    page.click('button[type="submit"]'),
  ])
}

async function shoot(browser, { width, height, label }) {
  const page = await browser.newPage()
  await page.setViewport({ width, height })

  await login(page, 'demo_a', 'album-demo-123')
  await page.waitForSelector('.featured-cover, .album-grid', { timeout: 10000 })
  await sleep(900) // 等封面缩略图加载
  await page.screenshot({ path: `${OUT}/${label}-album-list.png`, fullPage: false })

  // 相册详情 + 上传入口
  await page.click('.featured-cover, .album-card .album-link')
  await page.waitForSelector('.photo-grid, .empty', { timeout: 10000 })
  await sleep(900)
  await page.screenshot({ path: `${OUT}/${label}-album-detail.png`, fullPage: false })

  // 单张照片（深灰看图区 + 缩略图条）
  const photo = await page.$('.photo-tile')
  if (photo) {
    await photo.click()
    await page.waitForSelector('.photo-stage img', { timeout: 10000 })
    await sleep(900)
    await page.screenshot({ path: `${OUT}/${label}-photo-viewer.png`, fullPage: false })
  }

  // 我的相册
  await page.goto(`${BASE}/albums/mine`, { waitUntil: 'networkidle0' })
  await sleep(800)
  await page.screenshot({ path: `${OUT}/${label}-my-albums.png`, fullPage: false })

  await page.close()
}

async function shootAdmin(browser, { width, height, label }) {
  const page = await browser.newPage()
  await page.setViewport({ width, height })
  await login(page, 'admin', 'album-admin-123')
  await page.goto(`${BASE}/categories`, { waitUntil: 'networkidle0' })
  await sleep(800)
  await page.screenshot({ path: `${OUT}/${label}-admin-categories.png`, fullPage: false })
  await page.close()
}

async function shootAuth(browser, { width, height, label }) {
  const page = await browser.newPage()
  await page.setViewport({ width, height })
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle0' })
  await sleep(500)
  await page.screenshot({ path: `${OUT}/${label}-login.png`, fullPage: false })
  await page.close()
}

const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new' })
try {
  await shoot(browser, { width: 1440, height: 900, label: '1440x900' })
  await shoot(browser, { width: 1280, height: 720, label: '1280x720' })
  await shoot(browser, { width: 1024, height: 768, label: '1024x768' })
  await shootAdmin(browser, { width: 1440, height: 900, label: '1440x900' })
  await shootAuth(browser, { width: 1440, height: 900, label: '1440x900' })
  console.log(`完成：截图已保存到 ${OUT}`)
} finally {
  await browser.close()
}
