import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ReactFlow, Background, Controls, MiniMap, addEdge, useEdgesState, useNodesState,
  Handle, Position, type Connection, type NodeProps, type Node
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { Activity, Boxes, Braces, ChevronDown, CircleHelp, Cloud, Cpu, FilePlus2, Image, Play, Plus, Save, Settings2, Sparkles, Type, Upload, Video, Workflow } from 'lucide-react'

type FlowData = { label: string; detail?: string; prompt?: string; result?: string; imageUrl?: string; videoUrl?: string; tone?: string }
type FlowNode = Node<FlowData>

function StudioNode({ data, selected }: NodeProps<FlowNode>) {
  const Icon = data.tone === 'output' ? Image : data.tone === 'text' ? Type : data.tone === 'video' ? Video : Sparkles
  return <div className={`flow-node ${selected ? 'selected' : ''}`}>
    {data.tone !== 'text' && <Handle type="target" position={Position.Left} id={data.tone === 'image' || data.tone === 'video' ? 'prompt' : 'text'} className="port" />}
    <div className="node-heading"><span className="node-icon"><Icon size={15}/></span><span>{data.label}</span><span className="node-menu">···</span></div>
    <div className="node-detail">{data.detail}</div>
    {data.prompt && <div className="node-prompt">{data.prompt}</div>}
    {data.result && <div className="node-result">{data.result}</div>}
    {data.imageUrl && <img className="node-image-preview" src={data.imageUrl} alt="Generated image preview" />}
    {data.videoUrl && <video className="node-video-preview" src={data.videoUrl} controls playsInline preload="metadata" />}
    {data.tone !== 'output' && <Handle type="source" position={Position.Right} id={data.tone === 'image' ? 'image' : data.tone === 'video' ? 'video' : 'text'} className="port" />}
  </div>
}

const nodeTypes = { studio: StudioNode }
const initialNodes: FlowNode[] = [
  { id: 'prompt', type: 'studio', position: { x: 100, y: 170 }, data: { label: 'Text Prompt', detail: 'INPUT · TEXT', prompt: 'A cinematic rainy street in Lagos at night', tone: 'text' } },
  { id: 'enhance', type: 'studio', position: { x: 390, y: 170 }, data: { label: 'Prompt Refiner', detail: 'TEXT · TRANSFORM', prompt: 'Add atmosphere, lighting and lens detail' } },
  { id: 'preview', type: 'studio', position: { x: 680, y: 170 }, data: { label: 'Prompt Output', detail: 'OUTPUT · TEXT', result: 'Ready to connect a generation provider', tone: 'output' } },
]
const initialEdges = [
  { id: 'e1', source: 'prompt', sourceHandle: 'text', target: 'enhance', targetHandle: 'text', animated: true, style: { stroke: '#8b7cff', strokeWidth: 2 } },
  { id: 'e2', source: 'enhance', sourceHandle: 'text', target: 'preview', targetHandle: 'text', animated: true, style: { stroke: '#8b7cff', strokeWidth: 2 } },
]

export default function App() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)
  const [selected, setSelected] = useState<string | null>('prompt')
  const [running, setRunning] = useState(false)
  const [runProgress, setRunProgress] = useState(0)
  const [runMessage, setRunMessage] = useState('Run your graph to see node-by-node progress here.')
  const [workflowName, setWorkflowName] = useState('Untitled workflow')
  const [workspaceLoaded, setWorkspaceLoaded] = useState(false)
  const importInput = useRef<HTMLInputElement>(null)
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [comfyStatus, setComfyStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const selectedNode = useMemo(() => nodes.find(n => n.id === selected), [nodes, selected])

  useEffect(() => {
    try {
      const saved = localStorage.getItem('flowvibe.workspace.v1')
      if (saved) {
        const parsed = JSON.parse(saved) as { name?: string; nodes?: FlowNode[]; edges?: typeof initialEdges }
        if (Array.isArray(parsed.nodes) && Array.isArray(parsed.edges)) {
          setNodes(parsed.nodes)
          setEdges(parsed.edges)
          if (typeof parsed.name === 'string') setWorkflowName(parsed.name)
        }
      }
    } catch { localStorage.removeItem('flowvibe.workspace.v1') }
    setWorkspaceLoaded(true)
  }, [setEdges, setNodes])

  useEffect(() => {
    if (workspaceLoaded) localStorage.setItem('flowvibe.workspace.v1', JSON.stringify({ name: workflowName, nodes, edges }))
  }, [edges, nodes, workflowName, workspaceLoaded])

  useEffect(() => {
    const apiUrl = import.meta.env.VITE_FLOWVIBE_API_URL ?? 'http://localhost:8000'
    fetch(`${apiUrl}/health`).then(r => r.ok ? setApiStatus('online') : setApiStatus('offline')).catch(() => setApiStatus('offline'))
    fetch(`${apiUrl}/api/providers`).then(async response => {
      if (!response.ok) throw new Error('Provider status unavailable')
      const providers = await response.json() as Array<{ id: string; online?: boolean }>
      setComfyStatus(providers.find(provider => provider.id === 'comfyui')?.online ? 'online' : 'offline')
    }).catch(() => setComfyStatus('offline'))
  }, [])

  const onConnect = useCallback((connection: Connection) => setEdges(current => addEdge({ ...connection, animated: true, style: { stroke: '#8b7cff', strokeWidth: 2 } }, current)), [setEdges])
  const addNode = (tone: string, label: string, detail: string) => {
    const id = crypto.randomUUID()
    setNodes(current => [...current, { id, type: 'studio', position: { x: 250 + current.length * 28, y: 330 + current.length * 18 }, data: { label, detail, tone, prompt: tone === 'text' ? 'Write your prompt…' : tone === 'video' ? 'A confident Nigerian man in his early 30s, in a tasteful modern setting, looks directly into the camera and says clearly with natural Nigerian English delivery: "2027 will be the best year of my life." Warm, optimistic expression, subtle natural hand gestures, cinematic medium close-up, soft flattering light, realistic skin texture, steady camera, clean natural room ambience.' : undefined } }])
    setSelected(id)
  }
  const run = async () => {
    setRunning(true)
    setRunProgress(0)
    setRunMessage('Starting workflow…')
    try {
      const payload = {
        workflow: {
          id: 'canvas-workflow', name: workflowName,
          nodes: nodes.map(n => ({ id: n.id, type: n.data.tone === 'text' ? 'text.prompt' : n.data.tone === 'output' ? 'text.preview' : n.data.tone === 'image' ? 'image.comfyui' : n.data.tone === 'video' ? 'video.replicate' : 'text.uppercase', position: n.position, data: { prompt: n.data.prompt ?? '', text: n.data.prompt ?? '', width: 1024, height: 1024, steps: 25, duration: 30, resolution: '720p', aspect_ratio: '16:9', generate_audio: true } })),
          edges: edges.map(e => ({ id: e.id, source: e.source, source_handle: e.sourceHandle ?? 'text', target: e.target, target_handle: e.targetHandle ?? ((nodes.find(n => n.id === e.target)?.data.tone === 'image' || nodes.find(n => n.id === e.target)?.data.tone === 'video') ? 'prompt' : 'text') }))
        }
      }
      const apiUrl = import.meta.env.VITE_FLOWVIBE_API_URL ?? 'http://localhost:8000'
      const response = await fetch(`${apiUrl}/api/workflows/run/stream`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      if (!response.ok || !response.body) throw new Error(await response.text())
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let completed = false
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const messages = buffer.split('\n\n')
        buffer = messages.pop() ?? ''
        for (const message of messages) {
          const line = message.split('\n').find(part => part.startsWith('data: '))
          if (!line) continue
          const event = JSON.parse(line.slice(6)) as { status: string; progress: number; message: string; node_id?: string; outputs?: { text?: string; image_url?: string; video_url?: string } }
          setRunProgress(Math.round(event.progress * 100))
          setRunMessage(event.message || (event.node_id ? `Running node ${event.node_id}…` : event.status))
          if (event.status === 'node_completed' && event.node_id && event.outputs) {
            setNodes(current => current.map(n => n.id === event.node_id ? { ...n, data: { ...n.data, result: event.outputs?.text, imageUrl: event.outputs?.image_url, videoUrl: event.outputs?.video_url } } : n))
          }
          if (event.status === 'failed') throw new Error(event.message || 'Workflow execution failed.')
          if (event.status === 'completed') completed = true
        }
      }
      if (!completed) throw new Error('Workflow stream ended before completion.')
      setRunMessage('Workflow completed successfully.')
    } catch (error) {
      setRunMessage(error instanceof Error ? error.message : String(error))
      window.alert(`Workflow run failed: ${error instanceof Error ? error.message : String(error)}`)
    } finally { setRunning(false) }
  }
  const save = () => {
    const file = new Blob([JSON.stringify({ version: 1, id: 'flowvibe-workflow', name: workflowName, nodes, edges }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(file)
    const a = document.createElement('a'); a.href = url; a.download = `${workflowName.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'flowvibe-workflow'}.json`; a.click(); URL.revokeObjectURL(url)
  }
  const loadWorkflow = async (file?: File) => {
    if (!file) return
    try {
      const parsed = JSON.parse(await file.text()) as { name?: string; nodes?: FlowNode[]; edges?: typeof initialEdges }
      if (!Array.isArray(parsed.nodes) || !Array.isArray(parsed.edges) || !parsed.nodes.every(n => typeof n.id === 'string' && n.position && n.data) || !parsed.edges.every(e => typeof e.source === 'string' && typeof e.target === 'string')) {
        throw new Error('This file is not a valid FlowVibe workflow export.')
      }
      setNodes(parsed.nodes)
      setEdges(parsed.edges)
      setWorkflowName(typeof parsed.name === 'string' ? parsed.name : 'Imported workflow')
      setSelected(parsed.nodes[0]?.id ?? null)
      setRunProgress(0)
      setRunMessage('Workflow imported and ready to run.')
    } catch (error) { window.alert(error instanceof Error ? error.message : 'Could not import workflow.') }
    if (importInput.current) importInput.current.value = ''
  }

  return <main className="app-shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Workflow size={19}/></div><span>flow<span className="brand-accent">vibe</span></span><span className="version">BETA</span></div>
      <div className="project-name"><input value={workflowName} onChange={e => setWorkflowName(e.target.value)} aria-label="Workflow name"/><ChevronDown size={14}/></div>
      <div className="top-actions"><span className={`connection ${apiStatus}`}><i/> API {apiStatus}</span><span className={`connection ${comfyStatus}`}><i/> ComfyUI {comfyStatus}</span><input ref={importInput} type="file" accept="application/json,.json" hidden onChange={e => void loadWorkflow(e.target.files?.[0])}/><button className="quiet-btn" onClick={() => importInput.current?.click()}><Upload size={15}/> Import</button><button className="quiet-btn" onClick={save}><Save size={15}/> Export</button><button className="run-btn" onClick={run} disabled={running}><Play size={14} fill="currentColor"/>{running ? 'Running…' : 'Run workflow'}</button></div>
    </header>
    <div className="workspace">
      <aside className="sidebar">
        <div className="side-label">WORKSPACE</div>
        <button className="side-item active"><Workflow size={16}/> Canvas</button>
        <button className="side-item"><Boxes size={16}/> Node library <span className="side-count">3</span></button>
        <button className="side-item"><Cloud size={16}/> Assets</button>
        <div className="side-divider"/>
        <div className="side-label">ADD NODES <span>+</span></div>
        <button className="library-item" onClick={() => addNode('text', 'Text Prompt', 'INPUT · TEXT')}><span className="library-icon purple"><Type size={15}/></span><span><b>Text Prompt</b><small>Start with an idea</small></span><Plus size={14}/></button>
        <button className="library-item" onClick={() => addNode('transform', 'Prompt Refiner', 'TEXT · TRANSFORM')}><span className="library-icon blue"><Braces size={15}/></span><span><b>Prompt Refiner</b><small>Transform text</small></span><Plus size={14}/></button>
        <button className="library-item" onClick={() => addNode('image', 'ComfyUI Image', 'GENERATION · IMAGE')}><span className="library-icon orange"><Image size={15}/></span><span><b>ComfyUI Image</b><small>Generate with local ComfyUI</small></span><Plus size={14}/></button>
        <button className="library-item" onClick={() => addNode('video', 'Replicate Video', 'GENERATION · VIDEO')}><span className="library-icon orange"><Video size={15}/></span><span><b>Replicate Video</b><small>30s video with synced speech</small></span><Plus size={14}/></button>
        <button className="library-item" onClick={() => addNode('output', 'Text Output', 'OUTPUT · TEXT')}><span className="library-icon blue"><Braces size={15}/></span><span><b>Text Output</b><small>Preview text results</small></span><Plus size={14}/></button>
        <div className="sidebar-bottom"><div className="help-card"><CircleHelp size={17}/><span><b>Need a hand?</b><small>Explore the workflow guide</small></span></div><div className="user-row"><div className="avatar">F</div><span>FlowVibe Studio<small>Local workspace</small></span><Settings2 size={16}/></div></div>
      </aside>
      <section className="canvas-area">
        <div className="canvas-toolbar"><div><span className="canvas-breadcrumb">WORKFLOWS</span><span className="slash">/</span><b>{workflowName}</b></div><div className="canvas-tools"><span><span className="live-dot"/> {nodes.length} nodes</span><button onClick={() => addNode('text', 'Text Prompt', 'INPUT · TEXT')}><Plus size={14}/> Add node</button></div></div>
        <div className="canvas"><ReactFlow nodes={nodes} edges={edges} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={onConnect} onNodeClick={(_, node) => setSelected(node.id)} nodeTypes={nodeTypes} fitView minZoom={0.2} maxZoom={1.8} snapToGrid snapGrid={[16,16]}><Background color="#34364b" gap={24} size={1}/><Controls/><MiniMap nodeColor="#8274e8" maskColor="rgba(8,10,18,.7)"/></ReactFlow><div className="canvas-hint"><Activity size={13}/> Drag nodes · Connect ports · Scroll to zoom</div></div>
        <div className="bottom-panel"><div className="panel-tabs"><b>Execution</b><span>Workflow JSON</span><span>Console</span><span className="panel-spacer"/><span className="panel-muted">Local session</span></div><div className="execution-row"><span className="execution-icon"><Cpu size={16}/></span><span><b>{running ? 'Executing workflow' : 'Ready to execute'}</b><small>{runMessage}</small></span><span className="panel-spacer"/><span className="status-pill">{running ? `${runProgress}%` : runProgress === 100 ? 'DONE' : 'IDLE'}</span></div></div>
      </section>
      <aside className="inspector"><div className="inspector-head"><span>PROPERTIES</span><Settings2 size={15}/></div>{selectedNode ? <><div className="selected-title"><span className="selected-glyph"><Sparkles size={17}/></span><span><b>{selectedNode.data.label}</b><small>Node settings</small></span></div><label className="field-label">NODE NAME</label><input className="field-input" value={selectedNode.data.label} onChange={e => setNodes(current => current.map(n => n.id === selectedNode.id ? { ...n, data: { ...n.data, label: e.target.value } } : n))}/><label className="field-label">PROMPT / CONTENT</label><textarea className="field-textarea" value={selectedNode.data.prompt ?? ''} placeholder="Enter node content…" onChange={e => setNodes(current => current.map(n => n.id === selectedNode.id ? { ...n, data: { ...n.data, prompt: e.target.value } } : n))}/><div className="inspector-note"><Sparkles size={15}/><span>ComfyUI needs a local server and checkpoint. Replicate Video needs REPLICATE_API_TOKEN configured on the backend.</span></div></> : <p className="empty-inspector">Select a node to edit its properties.</p>}</aside>
    </div>
  </main>
}
