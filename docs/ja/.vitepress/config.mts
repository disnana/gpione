import { defineConfig } from 'vitepress'

// GitHub Pages: https://disnana.github.io/gpione/
export default defineConfig({
  lang: 'ja',
  title: 'GPIOOne',
  description: 'From Zero to One. シンプルで安全な Python GPIO ライブラリ',
  base: '/gpione/',
  cleanUrls: true,
  lastUpdated: true,
  // docs/ja/README.md は GitHub 上のフォルダ表示用。サイトではトップページにする
  rewrites: { 'README.md': 'index.md' },
  // リポジトリ直下のファイルへのリンクはサイト外
  ignoreDeadLinks: [/README\.en/],
  themeConfig: {
    nav: [
      { text: 'クイックスタート', link: '/quickstart' },
      { text: 'サンプル集', link: '/examples' },
      { text: 'GitHub', link: 'https://github.com/disnana/gpione' },
    ],
    sidebar: [
      {
        text: 'はじめに',
        items: [
          { text: 'トップ', link: '/' },
          { text: 'クイックスタート', link: '/quickstart' },
          { text: 'インストール', link: '/install' },
        ],
      },
      {
        text: '使い方',
        items: [
          { text: 'サンプル集', link: '/examples' },
          { text: '使い方と API', link: '/usage' },
          { text: 'イベント駆動 API', link: '/events' },
        ],
      },
      {
        text: '設計・開発',
        items: [
          { text: '設計思想と性能方針', link: '/design' },
          { text: 'Linux仮想GPIO CI', link: '/kernel-ci' },
          { text: 'トラブルシューティング', link: '/troubleshooting' },
        ],
      },
    ],
    socialLinks: [{ icon: 'github', link: 'https://github.com/disnana/gpione' }],
    search: { provider: 'local' },
    outline: { label: 'このページの内容' },
    docFooter: { prev: '前のページ', next: '次のページ' },
    lastUpdated: { text: '最終更新' },
    returnToTopLabel: 'ページの先頭へ',
    sidebarMenuLabel: 'メニュー',
    darkModeSwitchLabel: 'テーマ',
  },
})
