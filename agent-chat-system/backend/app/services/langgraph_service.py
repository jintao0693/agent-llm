"""
LangGraph对话引擎服务
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, AsyncGenerator
from datetime import datetime
import uuid

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field

from app.core.config import settings
from app.models.mcp_config import MCPConfig
from app.models.mcp_tool import MCPTool
from app.schemas.message import MessageCreate

logger = logging.getLogger(__name__)


class ConversationState(BaseModel):
    """对话状态模型"""
    messages: List[BaseMessage] = Field(default_factory=list)
    user_id: str
    conversation_id: str
    current_tool: Optional[str] = None
    tool_results: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    step_count: int = 0
    max_steps: int = 50


class LangGraphService:
    """LangGraph对话引擎服务"""
    
    def __init__(self):
        self.graphs: Dict[str, StateGraph] = {}
        self.models: Dict[str, Any] = {}
        self.tools: Dict[str, List[BaseTool]] = {}
        self.initialized = False
    
    async def initialize(self, db_session):
        """初始化LangGraph服务"""
        try:
            logger.info("正在初始化LangGraph服务...")
            
            # 加载MCP配置
            await self._load_mcp_configs(db_session)
            
            # 创建默认对话图
            await self._create_default_graph()
            
            self.initialized = True
            logger.info("LangGraph服务初始化完成")
            
        except Exception as e:
            logger.error(f"LangGraph服务初始化失败: {e}")
            raise
    
    async def _load_mcp_configs(self, db_session):
        """加载MCP配置"""
        try:
            # 获取所有激活的MCP配置
            active_configs = db_session.query(MCPConfig).filter(
                MCPConfig.is_active == True
            ).all()
            
            for config in active_configs:
                config_id = str(config.id)
                
                # 初始化模型
                model = await self._create_model_from_config(config)
                if model:
                    self.models[config_id] = model
                    logger.info(f"已加载模型配置: {config.name}")
                
                # 加载工具
                tools = await self._load_tools_for_config(config, db_session)
                if tools:
                    self.tools[config_id] = tools
                    logger.info(f"已加载 {len(tools)} 个工具: {config.name}")
            
            logger.info(f"共加载 {len(self.models)} 个模型配置和 {sum(len(tools) for tools in self.tools.values())} 个工具")
            
        except Exception as e:
            logger.error(f"加载MCP配置失败: {e}")
            raise
    
    async def _create_model_from_config(self, config: MCPConfig):
        """根据配置创建模型"""
        try:
            config_data = config.config_data
            config_type = config.config_type.lower()
            
            if config_type == "openai":
                return ChatOpenAI(
                    api_key=config_data.get("api_key"),
                    model=config_data.get("model", "gpt-3.5-turbo"),
                    temperature=config_data.get("temperature", 0.7),
                    max_tokens=config_data.get("max_tokens", 2000),
                    base_url=config_data.get("base_url")
                )
            
            elif config_type == "anthropic":
                return ChatAnthropic(
                    api_key=config_data.get("api_key"),
                    model=config_data.get("model", "claude-3-sonnet-20240229"),
                    temperature=config_data.get("temperature", 0.7),
                    max_tokens=config_data.get("max_tokens", 2000)
                )
            
            else:
                logger.warning(f"不支持的模型类型: {config_type}")
                return None
                
        except Exception as e:
            logger.error(f"创建模型失败: {e}")
            return None
    
    async def _load_tools_for_config(self, config: MCPConfig, db_session) -> List[BaseTool]:
        """为配置加载工具"""
        tools = []
        
        try:
            # 获取配置的所有启用工具
            mcp_tools = db_session.query(MCPTool).filter(
                MCPTool.config_id == config.id,
                MCPTool.is_enabled == True
            ).all()
            
            for mcp_tool in mcp_tools:
                tool = await self._create_tool_from_mcp_tool(mcp_tool)
                if tool:
                    tools.append(tool)
            
        except Exception as e:
            logger.error(f"加载工具失败: {e}")
        
        return tools
    
    async def _create_tool_from_mcp_tool(self, mcp_tool: MCPTool) -> Optional[BaseTool]:
        """从MCP工具创建LangChain工具"""
        try:
            # 这里应该根据工具类型创建相应的工具实例
            # 目前返回一个模拟工具
            
            class CustomTool(BaseTool):
                name: str = mcp_tool.tool_name
                description: str = mcp_tool.description or f"工具: {mcp_tool.tool_name}"
                
                def _run(self, query: str) -> str:
                    return f"工具 {self.name} 执行结果: {query}"
                
                async def _arun(self, query: str) -> str:
                    return f"工具 {self.name} 异步执行结果: {query}"
            
            return CustomTool()
            
        except Exception as e:
            logger.error(f"创建工具失败: {e}")
            return None
    
    async def _create_default_graph(self):
        """创建默认对话图"""
        try:
            # 创建状态图
            workflow = StateGraph(ConversationState)
            
            # 添加节点
            workflow.add_node("process_input", self._process_input_node)
            workflow.add_node("generate_response", self._generate_response_node)
            workflow.add_node("execute_tools", self._execute_tools_node)
            workflow.add_node("finalize_response", self._finalize_response_node)
            
            # 设置入口点
            workflow.set_entry_point("process_input")
            
            # 添加边
            workflow.add_edge("process_input", "generate_response")
            workflow.add_conditional_edges(
                "generate_response",
                self._should_use_tools,
                {
                    "use_tools": "execute_tools",
                    "no_tools": "finalize_response"
                }
            )
            workflow.add_edge("execute_tools", "generate_response")
            workflow.add_edge("finalize_response", END)
            
            # 编译图
            self.graphs["default"] = workflow.compile()
            logger.info("默认对话图创建完成")
            
        except Exception as e:
            logger.error(f"创建默认对话图失败: {e}")
            raise
    
    async def _process_input_node(self, state: ConversationState) -> ConversationState:
        """处理输入节点"""
        try:
            state.step_count += 1
            
            # 添加系统消息（如果是第一条消息）
            if len(state.messages) == 1:
                system_message = SystemMessage(
                    content="你是一个智能助手，能够帮助用户解答问题和完成任务。请用中文回复。"
                )
                state.messages.insert(0, system_message)
            
            logger.info(f"处理输入节点 - 步骤 {state.step_count}")
            return state
            
        except Exception as e:
            logger.error(f"处理输入节点失败: {e}")
            raise
    
    async def _generate_response_node(self, state: ConversationState) -> ConversationState:
        """生成响应节点"""
        try:
            # 获取默认模型（使用第一个可用的模型）
            if not self.models:
                # 如果没有配置模型，使用默认模型
                model = ChatOpenAI(
                    api_key=settings.OPENAI_API_KEY or "sk-test",
                    model="gpt-3.5-turbo",
                    temperature=0.7
                )
            else:
                model = list(self.models.values())[0]
            
            # 生成响应
            response = await model.ainvoke(state.messages)
            
            # 检查是否需要使用工具
            if hasattr(response, 'tool_calls') and response.tool_calls:
                state.current_tool = response.tool_calls[0]['name']
                state.metadata['tool_calls'] = response.tool_calls
            
            # 添加AI响应到消息列表
            state.messages.append(response)
            
            logger.info(f"生成响应节点 - 步骤 {state.step_count}")
            return state
            
        except Exception as e:
            logger.error(f"生成响应节点失败: {e}")
            # 返回错误响应
            error_message = AIMessage(content="抱歉，我遇到了一些问题，请稍后再试。")
            state.messages.append(error_message)
            return state
    
    async def _execute_tools_node(self, state: ConversationState) -> ConversationState:
        """执行工具节点"""
        try:
            if state.current_tool and state.current_tool in [tool.name for tools in self.tools.values() for tool in tools]:
                # 执行工具
                tool_result = f"工具 {state.current_tool} 执行完成"
                state.tool_results[state.current_tool] = tool_result
                
                # 添加工具结果消息
                tool_message = AIMessage(content=f"工具执行结果: {tool_result}")
                state.messages.append(tool_message)
            
            state.current_tool = None
            logger.info(f"执行工具节点 - 步骤 {state.step_count}")
            return state
            
        except Exception as e:
            logger.error(f"执行工具节点失败: {e}")
            return state
    
    async def _finalize_response_node(self, state: ConversationState) -> ConversationState:
        """最终化响应节点"""
        try:
            # 更新元数据
            state.metadata.update({
                "completed_at": datetime.utcnow().isoformat(),
                "total_steps": state.step_count,
                "tools_used": list(state.tool_results.keys())
            })
            
            logger.info(f"最终化响应节点 - 步骤 {state.step_count}")
            return state
            
        except Exception as e:
            logger.error(f"最终化响应节点失败: {e}")
            return state
    
    def _should_use_tools(self, state: ConversationState) -> str:
        """判断是否需要使用工具"""
        if state.current_tool and state.step_count < state.max_steps:
            return "use_tools"
        return "no_tools"
    
    async def process_message(
        self, 
        user_message: str, 
        conversation_id: str, 
        user_id: str,
        config_id: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """处理用户消息并流式返回响应"""
        
        if not self.initialized:
            yield {
                "type": "error",
                "content": "LangGraph服务未初始化",
                "timestamp": datetime.utcnow().isoformat()
            }
            return
        
        try:
            # 创建对话状态
            state = ConversationState(
                messages=[HumanMessage(content=user_message)],
                user_id=user_id,
                conversation_id=conversation_id,
                metadata={
                    "started_at": datetime.utcnow().isoformat(),
                    "config_id": config_id
                }
            )
            
            # 获取对话图
            graph = self.graphs.get("default")
            if not graph:
                yield {
                    "type": "error",
                    "content": "对话图未找到",
                    "timestamp": datetime.utcnow().isoformat()
                }
                return
            
            # 流式处理
            yield {
                "type": "start",
                "content": "开始处理消息...",
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # 执行对话图
            async for chunk in graph.astream(state):
                for node_name, node_state in chunk.items():
                    if node_name == "finalize_response":
                        # 获取最后的AI响应
                        ai_messages = [msg for msg in node_state.messages if isinstance(msg, AIMessage)]
                        if ai_messages:
                            last_response = ai_messages[-1]
                            yield {
                                "type": "message",
                                "content": last_response.content,
                                "metadata": node_state.metadata,
                                "timestamp": datetime.utcnow().isoformat()
                            }
                    else:
                        yield {
                            "type": "progress",
                            "node": node_name,
                            "step": node_state.step_count,
                            "timestamp": datetime.utcnow().isoformat()
                        }
            
            yield {
                "type": "complete",
                "content": "消息处理完成",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
            yield {
                "type": "error",
                "content": f"处理消息时出错: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def get_available_models(self) -> List[Dict[str, Any]]:
        """获取可用模型列表"""
        models = []
        for config_id, model in self.models.items():
            models.append({
                "config_id": config_id,
                "model_type": type(model).__name__,
                "model_name": getattr(model, 'model_name', 'unknown'),
                "available": True
            })
        return models
    
    async def get_available_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表"""
        all_tools = []
        for config_id, tools in self.tools.items():
            for tool in tools:
                all_tools.append({
                    "config_id": config_id,
                    "tool_name": tool.name,
                    "description": tool.description,
                    "available": True
                })
        return all_tools
    
    async def reload_config(self, db_session):
        """重新加载配置"""
        try:
            logger.info("重新加载LangGraph配置...")
            
            # 清空现有配置
            self.models.clear()
            self.tools.clear()
            self.graphs.clear()
            
            # 重新初始化
            await self.initialize(db_session)
            
            logger.info("LangGraph配置重新加载完成")
            
        except Exception as e:
            logger.error(f"重新加载配置失败: {e}")
            raise
    
    def get_service_status(self) -> Dict[str, Any]:
        """获取服务状态"""
        return {
            "initialized": self.initialized,
            "models_count": len(self.models),
            "tools_count": sum(len(tools) for tools in self.tools.values()),
            "graphs_count": len(self.graphs),
            "timestamp": datetime.utcnow().isoformat()
        }


# 全局LangGraph服务实例
langgraph_service = LangGraphService()


async def get_langgraph_service() -> LangGraphService:
    """获取LangGraph服务实例"""
    return langgraph_service


async def initialize_langgraph_service(db_session):
    """初始化LangGraph服务"""
    await langgraph_service.initialize(db_session)