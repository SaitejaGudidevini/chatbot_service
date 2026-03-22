import { useState, useRef, useCallback } from 'react'
import { motion } from 'motion/react'
import { Plus, Trash2, Upload, Loader2, CheckCircle2 } from 'lucide-react'
import { useClients, useCreateClient } from '../hooks/use-clients'
import { useUpload, useUploadStatus } from '../hooks/use-upload'
import { useAuthStore } from '../stores/auth-store'
import { toast } from '../components/ui/Toast'
import { LoadingSpinner } from '../components/ui/LoadingSpinner'

function copyToClipboard(text: string) {
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text).then(
      () => toast('Copied!'),
      () => fallbackCopy(text),
    )
  } else {
    fallbackCopy(text)
  }
}

function fallbackCopy(text: string) {
  const ta = document.createElement('textarea')
  ta.value = text
  ta.style.position = 'fixed'
  ta.style.opacity = '0'
  document.body.appendChild(ta)
  ta.select()
  document.execCommand('copy')
  document.body.removeChild(ta)
  toast('Copied!')
}

// ── Create Client Card ──

function CreateClientCard() {
  const [name, setName] = useState('')
  const [newKey, setNewKey] = useState<string | null>(null)
  const createClient = useCreateClient()

  const handleCreate = () => {
    if (!name.trim()) return
    createClient.mutate(name.trim(), {
      onSuccess: (data) => {
        setNewKey(data.api_key)
        setName('')
        toast('Client created')
      },
      onError: (err) => toast(err.message, 'error'),
    })
  }

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)] mb-4">Create New Client</h2>
      <div className="flex items-end gap-3">
        <div className="flex-1">
          <label className="block text-sm text-[var(--foreground-secondary)] mb-2">Client Name</label>
          <input
            type="text"
            placeholder="Enter client name..."
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
            className="w-full px-4 py-2.5 bg-[var(--elevated)] rounded-lg border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all"
          />
        </div>
        <button
          onClick={handleCreate}
          disabled={createClient.isPending || !name.trim()}
          className="px-6 py-2.5 bg-[#6366F1] text-white rounded-lg font-medium flex items-center gap-2 hover:bg-[#6366F1]/90 transition-all shadow-lg shadow-[#6366F1]/20 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Plus className="w-4 h-4" />
          Create
        </button>
      </div>
      {newKey && (
        <div className="mt-4 p-4 bg-[#F59E0B]/10 border border-[#F59E0B]/30 rounded-lg">
          <p className="text-sm font-semibold text-[#F59E0B] mb-2">
            Save this key! It won't be shown again.
          </p>
          <div className="flex items-center gap-2">
            <code className="flex-1 text-xs font-mono text-[var(--foreground-secondary)] bg-[var(--elevated)] px-3 py-2 rounded break-all">
              {newKey}
            </code>
            <button
              onClick={() => copyToClipboard(newKey)}
              className="px-3 py-2 text-xs bg-[var(--elevated)] hover:bg-[var(--border)] rounded-lg font-medium text-[var(--foreground-secondary)] transition-colors shrink-0"
            >
              Copy
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// ── Clients Table Card ──

function ClientsTableCard() {
  const { data: clients, isLoading } = useClients()

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 overflow-hidden">
      <div className="p-6 border-b border-[var(--border)]/50">
        <h2 className="text-lg font-semibold text-[var(--foreground)]">Clients</h2>
        <p className="text-xs text-[var(--foreground-secondary)] mt-1">Manage API access for healthcare organizations</p>
      </div>
      {isLoading ? (
        <div className="flex justify-center py-12">
          <LoadingSpinner />
        </div>
      ) : !clients?.length ? (
        <p className="text-sm text-[var(--foreground-muted)] text-center py-12">No clients yet</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-[var(--elevated)]">
                <th className="text-left px-6 py-3 text-xs font-semibold text-[var(--foreground-secondary)]">Name</th>
                <th className="text-left px-6 py-3 text-xs font-semibold text-[var(--foreground-secondary)]">API Key</th>
                <th className="text-left px-6 py-3 text-xs font-semibold text-[var(--foreground-secondary)]">Created</th>
                <th className="text-left px-6 py-3 text-xs font-semibold text-[var(--foreground-secondary)]">Status</th>
                <th className="text-right px-6 py-3 text-xs font-semibold text-[var(--foreground-secondary)]">Actions</th>
              </tr>
            </thead>
            <tbody>
              {clients.map((c, index) => (
                <motion.tr
                  key={c.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="border-t border-[var(--border)]/50 hover:bg-[var(--elevated)]/50 transition-colors"
                >
                  <td className="px-6 py-4 text-sm font-medium text-[var(--foreground)]">{c.name}</td>
                  <td className="px-6 py-4">
                    <button
                      onClick={() => copyToClipboard(c.id)}
                      className="text-sm text-[var(--foreground-secondary)] font-mono hover:text-[var(--foreground)] transition-colors"
                    >
                      {c.id.slice(0, 12)}...
                    </button>
                  </td>
                  <td className="px-6 py-4 text-sm text-[var(--foreground-secondary)]">
                    {new Date(c.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                  </td>
                  <td className="px-6 py-4">
                    {c.is_active ? (
                      <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-[#22C55E]/10 text-[#22C55E] border border-[#22C55E]/30">
                        active
                      </span>
                    ) : (
                      <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-[var(--foreground-muted)]/10 text-[var(--foreground-muted)] border border-[var(--foreground-muted)]/30">
                        inactive
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button className="p-2 rounded hover:bg-[var(--elevated)] transition-colors group">
                      <Trash2 className="w-4 h-4 text-[var(--foreground-muted)] group-hover:text-[#EF4444]" />
                    </button>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// ── Upload Pipeline Card ──

const pipelineSteps = [
  { key: 'parsing', label: 'Parsing', description: 'Extracting content from uploaded documents' },
  { key: 'chunking', label: 'Chunking', description: 'Breaking content into logical segments' },
  { key: 'embedding', label: 'Embedding', description: 'Generating vector embeddings for search' },
]

type StepState = 'pending' | 'active' | 'complete'

function getStepStates(status: string | undefined): StepState[] {
  if (!status) return ['pending', 'pending', 'pending']
  const phases: Record<string, StepState[]> = {
    queued: ['pending', 'pending', 'pending'],
    parsing: ['active', 'pending', 'pending'],
    dedup: ['complete', 'active', 'pending'],
    processing: ['complete', 'active', 'pending'],
    embedding: ['complete', 'complete', 'active'],
    committing: ['complete', 'complete', 'active'],
    complete: ['complete', 'complete', 'complete'],
    failed: ['complete', 'complete', 'complete'],
  }
  return phases[status] ?? ['pending', 'pending', 'pending']
}

function UploadPipelineCard() {
  const clientId = useAuthStore((s) => s.clientId)
  const [file, setFile] = useState<File | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const uploadMutation = useUpload()
  const { data: status } = useUploadStatus(jobId)

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped && dropped.name.endsWith('.json')) {
      setFile(dropped)
    } else {
      toast('Please drop a .json file', 'error')
    }
  }, [])

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0]
    if (selected) setFile(selected)
  }

  const handleUpload = () => {
    if (!file || !clientId) return
    setJobId(null)
    uploadMutation.mutate(
      { clientId, file },
      {
        onSuccess: (data) => {
          setJobId(data.job_id)
          toast('Upload started')
        },
        onError: (err) => toast(err.message, 'error'),
      },
    )
  }

  const isComplete = status?.status === 'complete'
  const isFailed = status?.status === 'failed'
  const isProcessing = jobId !== null && !isComplete && !isFailed
  const stepStates = getStepStates(status?.status)

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)]">Document Upload Pipeline</h2>
      <p className="text-xs text-[var(--foreground-secondary)] mb-6">Upload documents to be processed and added to the knowledge base</p>

      {/* Drag & Drop Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !isProcessing && fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-12 transition-all cursor-pointer ${
          dragging
            ? 'border-[#6366F1] bg-[#6366F1]/5'
            : 'border-[var(--border)] hover:border-[#6366F1]/50 hover:bg-[var(--elevated)]/50'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".json"
          onChange={handleFileSelect}
          className="hidden"
        />
        <div className="flex flex-col items-center">
          <div className={`w-16 h-16 rounded-full flex items-center justify-center mb-4 ${
            dragging ? 'bg-[#6366F1]/20' : 'bg-[var(--elevated)]'
          }`}>
            <Upload className={`w-8 h-8 ${dragging ? 'text-[#6366F1]' : 'text-[var(--foreground-muted)]'}`} />
          </div>
          {file ? (
            <p className="text-sm font-medium text-[var(--foreground)]">{file.name}</p>
          ) : (
            <>
              <p className="text-sm font-medium text-[var(--foreground)] mb-1">
                {dragging ? 'Drop files here' : 'Drag and drop files here'}
              </p>
              <p className="text-xs text-[var(--foreground-secondary)] mb-4">or</p>
              <span className="px-6 py-2.5 bg-[var(--elevated)] text-[var(--foreground)] rounded-lg text-sm font-medium hover:bg-[var(--border)] transition-all">
                Browse Files
              </span>
            </>
          )}
        </div>
      </div>

      {file && !isProcessing && !isComplete && (
        <button
          onClick={handleUpload}
          disabled={uploadMutation.isPending}
          className="mt-4 w-full px-4 py-2.5 bg-[#6366F1] text-white rounded-lg text-sm font-medium hover:bg-[#6366F1]/90 disabled:opacity-50 transition-all shadow-lg shadow-[#6366F1]/20"
        >
          {uploadMutation.isPending ? 'Starting...' : 'Upload & Process'}
        </button>
      )}

      {/* Pipeline Visualization */}
      {jobId && status && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-6 space-y-2"
        >
          {pipelineSteps.map((step, i) => {
            const state = stepStates[i]
            return (
              <div key={step.key} className="relative">
                <div className={`flex items-center gap-4 p-4 rounded-lg border transition-all ${
                  state === 'active'
                    ? 'bg-[#22D3EE]/5 border-[#22D3EE]/50'
                    : state === 'complete'
                      ? 'bg-[#22C55E]/5 border-[#22C55E]/30'
                      : 'bg-[var(--elevated)] border-[var(--border)]'
                }`}>
                  <div className={`flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center border-2 ${
                    state === 'active'
                      ? 'bg-[#22D3EE]/10 border-[#22D3EE]'
                      : state === 'complete'
                        ? 'bg-[#22C55E]/10 border-[#22C55E]'
                        : 'bg-[var(--elevated)] border-[var(--border)]'
                  }`}>
                    {state === 'active' ? (
                      <Loader2 className="w-5 h-5 text-[#22D3EE] animate-spin" />
                    ) : state === 'complete' ? (
                      <CheckCircle2 className="w-5 h-5 text-[#22C55E]" />
                    ) : (
                      <div className="w-2 h-2 rounded-full bg-[var(--foreground-muted)]" />
                    )}
                  </div>
                  <div className="flex-1">
                    <p className={`text-sm font-semibold ${
                      state === 'active'
                        ? 'text-[#22D3EE]'
                        : state === 'complete'
                          ? 'text-[#22C55E]'
                          : 'text-[var(--foreground-muted)]'
                    }`}>{step.label}</p>
                    <p className="text-xs text-[var(--foreground-secondary)]">{step.description}</p>
                  </div>
                  {state === 'active' && (
                    <span className="text-xs text-[#22D3EE] font-medium">Processing...</span>
                  )}
                </div>
                {i < pipelineSteps.length - 1 && (
                  <div className={`absolute left-7 top-full w-0.5 h-2 ${
                    stepStates[i + 1] !== 'pending' ? 'bg-[#22C55E]' : 'bg-[var(--border)]'
                  }`} />
                )}
              </div>
            )
          })}
        </motion.div>
      )}

      {/* Completion Banner */}
      {isComplete && (
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="mt-4 p-4 bg-[#22C55E]/10 border border-[#22C55E]/30 rounded-lg flex items-center gap-3"
        >
          <CheckCircle2 className="w-5 h-5 text-[#22C55E] flex-shrink-0" />
          <div>
            <p className="text-sm font-semibold text-[#22C55E]">Upload Complete</p>
            <p className="text-xs text-[var(--foreground-secondary)]">
              Documents processed successfully and added to knowledge base
              {status?.result && ` — ${status.result.qa_pairs_new} new, ${status.result.qa_pairs_unchanged} unchanged of ${status.result.qa_pairs_total} total`}
            </p>
          </div>
        </motion.div>
      )}

      {isFailed && status?.error && (
        <div className="mt-4 p-4 bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-lg">
          <p className="text-sm font-semibold text-[#EF4444]">Upload Failed</p>
          <p className="text-xs text-[var(--foreground-secondary)]">{status.error}</p>
        </div>
      )}
    </div>
  )
}

// ── Admin Page ──

export function AdminPage() {
  return (
    <div className="max-w-7xl mx-auto p-8 space-y-8">
      <CreateClientCard />
      <ClientsTableCard />
      <UploadPipelineCard />
    </div>
  )
}
