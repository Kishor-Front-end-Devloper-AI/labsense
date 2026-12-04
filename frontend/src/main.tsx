import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import {AuthProvider,AuthGate} from './Auth'
import './styles.css'
import './pages.css'
import './settings.css'
import './workspace.css'
import '@xyflow/react/dist/style.css'

const client = new QueryClient({defaultOptions:{queries:{staleTime:20_000,retry:1,refetchOnWindowFocus:false}}})
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={client}><BrowserRouter><AuthProvider><AuthGate><App/></AuthGate></AuthProvider></BrowserRouter></QueryClientProvider></React.StrictMode>)
