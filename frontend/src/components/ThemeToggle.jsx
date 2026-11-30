import { useState } from 'react'
import { Moon, Sun } from 'lucide-react'

function currentTheme() {
  return document.documentElement.dataset.theme || 'light'
}

export default function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme)
  const nextTheme = theme === 'dark' ? 'light' : 'dark'

  function toggleTheme() {
    document.documentElement.dataset.theme = nextTheme
    localStorage.setItem('theme', nextTheme)
    setTheme(nextTheme)
  }

  return <button className="theme-toggle" type="button" onClick={toggleTheme} aria-label={`Switch to ${nextTheme} mode`} title={`Switch to ${nextTheme} mode`}>
    {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
  </button>
}
