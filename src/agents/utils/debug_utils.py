"""
Utilitários para debug e inspeção de estado do LangGraph.
Facilita rastreamento e debugging de execuções.
"""

import json
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path


class StateInspector:
    """Inspetor de estado para debugging."""
    
    def __init__(self, output_dir: str = "debug_traces"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.current_trace_id = None
        self.trace_steps = []
    
    def start_trace(self, trace_id: str = None):
        """Inicia um novo trace."""
        self.current_trace_id = trace_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.trace_steps = []
        return self.current_trace_id
    
    def capture_state(
        self, 
        step_name: str, 
        state: Dict[str, Any],
        agent_name: str = None
    ):
        """Captura snapshot do estado em um passo."""
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "step_name": step_name,
            "agent_name": agent_name,
            "state_snapshot": self._serialize_state(state)
        }
        self.trace_steps.append(snapshot)
    
    def _serialize_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Serializa estado para JSON (remove objetos não serializáveis)."""
        serialized = {}
        
        for key, value in state.items():
            try:
                # Tentar serializar
                json.dumps(value)
                serialized[key] = value
            except (TypeError, ValueError):
                # Se não conseguir, converter para string
                serialized[key] = str(type(value))
        
        return serialized
    
    def save_trace(self, filename: str = None):
        """Salva o trace completo em arquivo."""
        if not self.current_trace_id:
            return None
        
        filename = filename or f"trace_{self.current_trace_id}.json"
        filepath = self.output_dir / filename
        
        trace_data = {
            "trace_id": self.current_trace_id,
            "total_steps": len(self.trace_steps),
            "steps": self.trace_steps
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(trace_data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def print_state_summary(self, state: Dict[str, Any]):
        """Imprime resumo do estado atual."""
        print("\n" + "="*60)
        print("📊 STATE SUMMARY")
        print("="*60)
        
        # Campos importantes
        important_fields = [
            "next_agent",
            "plan_approved",
            "execution_success",
            "validation_status",
            "execution_progress",
            "checkpoint_data"
        ]
        
        for field in important_fields:
            if field in state:
                value = state[field]
                if isinstance(value, dict):
                    print(f"\n{field}:")
                    for k, v in value.items():
                        print(f"  {k}: {v}")
                else:
                    print(f"{field}: {value}")
        
        # Contar mensagens
        messages = state.get("messages", [])
        print(f"\nTotal messages: {len(messages)}")
        
        print("="*60 + "\n")


class GraphDebugger:
    """Debugger para rastrear execução do grafo."""
    
    def __init__(self):
        self.execution_path = []
        self.node_timings = {}
        self.errors = []
    
    def on_node_enter(self, node_name: str):
        """Callback ao entrar em um nó."""
        self.execution_path.append({
            "node": node_name,
            "enter_time": datetime.now(),
            "exit_time": None
        })
        print(f"➡️  Entering node: {node_name}")
    
    def on_node_exit(self, node_name: str):
        """Callback ao sair de um nó."""
        if self.execution_path and self.execution_path[-1]["node"] == node_name:
            self.execution_path[-1]["exit_time"] = datetime.now()
            
            # Calcular duração
            enter_time = self.execution_path[-1]["enter_time"]
            exit_time = self.execution_path[-1]["exit_time"]
            duration = (exit_time - enter_time).total_seconds()
            
            self.node_timings[node_name] = self.node_timings.get(node_name, [])
            self.node_timings[node_name].append(duration)
            
            print(f"⬅️  Exiting node: {node_name} (took {duration:.2f}s)")
    
    def on_error(self, node_name: str, error: Exception):
        """Callback em caso de erro."""
        self.errors.append({
            "node": node_name,
            "error": str(error),
            "error_type": type(error).__name__,
            "timestamp": datetime.now().isoformat()
        })
        print(f"❌ Error in node {node_name}: {error}")
    
    def print_execution_summary(self):
        """Imprime resumo da execução."""
        print("\n" + "="*60)
        print("🔍 EXECUTION SUMMARY")
        print("="*60)
        
        print(f"\nExecution path:")
        for i, step in enumerate(self.execution_path, 1):
            duration = ""
            if step["exit_time"]:
                dur = (step["exit_time"] - step["enter_time"]).total_seconds()
                duration = f" ({dur:.2f}s)"
            print(f"  {i}. {step['node']}{duration}")
        
        print(f"\nNode timings (average):")
        for node, timings in self.node_timings.items():
            avg = sum(timings) / len(timings)
            print(f"  {node}: {avg:.2f}s (called {len(timings)}x)")
        
        if self.errors:
            print(f"\nErrors encountered: {len(self.errors)}")
            for err in self.errors:
                print(f"  - {err['node']}: {err['error_type']}")
        
        print("="*60 + "\n")


def create_debug_wrapper(agent_graph, enable_debug=True):
    """
    Cria wrapper para o grafo com debugging habilitado.
    
    Args:
        agent_graph: Grafo compilado
        enable_debug: Se deve habilitar debug
    
    Returns:
        Grafo com debugging
    """
    if not enable_debug:
        return agent_graph
    
    inspector = StateInspector()
    debugger = GraphDebugger()
    
    # Wrapper para invoke
    original_invoke = agent_graph.invoke
    
    def debug_invoke(state, config=None):
        trace_id = inspector.start_trace()
        print(f"\n🚀 Starting execution (trace: {trace_id})")
        
        try:
            # Capturar estado inicial
            inspector.capture_state("initial", state)
            
            # Executar
            result = original_invoke(state, config)
            
            # Capturar estado final
            inspector.capture_state("final", result)
            
            # Salvar trace
            trace_file = inspector.save_trace()
            print(f"\n✅ Execution completed. Trace saved to: {trace_file}")
            
            # Imprimir resumos
            debugger.print_execution_summary()
            inspector.print_state_summary(result)
            
            return result
            
        except Exception as e:
            debugger.on_error("graph", e)
            inspector.save_trace(f"trace_{trace_id}_ERROR.json")
            raise
    
    agent_graph.invoke = debug_invoke
    
    return agent_graph


# Utilitário para visualizar diferenças de estado
def diff_states(state1: Dict[str, Any], state2: Dict[str, Any]) -> Dict[str, Any]:
    """Compara dois estados e retorna as diferenças."""
    diff = {
        "added": {},
        "removed": {},
        "changed": {}
    }
    
    # Chaves adicionadas
    for key in set(state2.keys()) - set(state1.keys()):
        diff["added"][key] = state2[key]
    
    # Chaves removidas
    for key in set(state1.keys()) - set(state2.keys()):
        diff["removed"][key] = state1[key]
    
    # Chaves modificadas
    for key in set(state1.keys()) & set(state2.keys()):
        if state1[key] != state2[key]:
            diff["changed"][key] = {
                "old": state1[key],
                "new": state2[key]
            }
    
    return diff
