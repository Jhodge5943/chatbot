import streamlit as st
from langchain_anthropic import ChatAnthropic
import os

st.title("🤖 Claude Chatbot")

# Initialize session state for token tracking
if 'total_input_tokens' not in st.session_state:
    st.session_state.total_input_tokens = 0
if 'total_output_tokens' not in st.session_state:
    st.session_state.total_output_tokens = 0
if 'total_requests' not in st.session_state:
    st.session_state.total_requests = 0
if 'request_history' not in st.session_state:
    st.session_state.request_history = []

# Try to get API key from secrets first, fallback to manual input
try:
    anthropic_api_key = st.secrets["anthropic_api_key"]
    st.sidebar.success("✅ API key loaded from secure storage")
except (KeyError, FileNotFoundError):
    anthropic_api_key = st.sidebar.text_input("Anthropic API Key", type="password")
    if not anthropic_api_key:
        st.sidebar.warning("⚠️ Please enter your API key or add it to .streamlit/secrets.toml")

# Claude model selection
st.sidebar.markdown("---")
st.sidebar.markdown("### 🤖 Select Claude Model")

# Available Claude models with descriptions
claude_models = {
    "claude-3-5-sonnet-20241022": {
        "name": "Claude 3.5 Sonnet",
        "description": "Latest and most capable model with excellent reasoning and creativity",
        "speed": "Fast",
        "cost": "Medium"
    },
    "claude-3-sonnet-20240229": {
        "name": "Claude 3 Sonnet", 
        "description": "Balanced performance with strong reasoning capabilities",
        "speed": "Fast",
        "cost": "Medium"
    },
    "claude-3-haiku-20240307": {
        "name": "Claude 3 Haiku",
        "description": "Fastest and most cost-effective for simple tasks",
        "speed": "Very Fast",
        "cost": "Low"
    },
    "claude-3-opus-20240229": {
        "name": "Claude 3 Opus",
        "description": "Most powerful model for complex reasoning and analysis",
        "speed": "Slow",
        "cost": "High"
    }
}

# Create model selection dropdown
selected_model_id = st.sidebar.selectbox(
    "Choose a model:",
    options=list(claude_models.keys()),
    format_func=lambda x: claude_models[x]["name"]
)

# Display model information
if selected_model_id:
    model_info = claude_models[selected_model_id]
    st.sidebar.markdown(f"**{model_info['name']}**")
    st.sidebar.markdown(f"*{model_info['description']}*")
    st.sidebar.markdown(f"**Speed:** {model_info['speed']} | **Cost:** {model_info['cost']}")

# Token utilization section
st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Token Utilization")

# Current session stats
st.sidebar.metric("Total Requests", st.session_state.total_requests)
st.sidebar.metric("Input Tokens", f"{st.session_state.total_input_tokens:,}")
st.sidebar.metric("Output Tokens", f"{st.session_state.total_output_tokens:,}")
st.sidebar.metric("Total Tokens", f"{st.session_state.total_input_tokens + st.session_state.total_output_tokens:,}")

# Cost estimation (approximate rates as of 2024)
def estimate_cost(input_tokens, output_tokens, model_name):
    # Approximate pricing per 1M tokens (input/output)
    pricing = {
        "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
        "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
        "claude-3-opus-20240229": {"input": 15.0, "output": 75.0}
    }
    
    if model_name in pricing:
        input_cost = (input_tokens / 1_000_000) * pricing[model_name]["input"]
        output_cost = (output_tokens / 1_000_000) * pricing[model_name]["output"]
        return input_cost + output_cost
    return 0

if st.session_state.total_requests > 0:
    estimated_cost = estimate_cost(
        st.session_state.total_input_tokens, 
        st.session_state.total_output_tokens, 
        selected_model_id
    )
    st.sidebar.metric("Estimated Cost", f"${estimated_cost:.4f}")
    
    # Reset button
    if st.sidebar.button("🔄 Reset Stats", use_container_width=True):
        st.session_state.total_input_tokens = 0
        st.session_state.total_output_tokens = 0
        st.session_state.total_requests = 0
        st.session_state.request_history = []
        st.rerun()

# Recent requests history
if st.session_state.request_history:
    with st.sidebar.expander("📋 Recent Requests"):
        for i, req in enumerate(reversed(st.session_state.request_history[-5:])):
            model_display = claude_models.get(req['model'], {}).get('name', req['model'])
            st.markdown(f"**Request {len(st.session_state.request_history) - i}**")
            st.markdown(f"Model: {model_display}")
            st.markdown(f"Time: {req['timestamp']}")
            st.markdown(f"Tokens: {req['input_tokens']} → {req['output_tokens']} ({req['total_tokens']} total)")
            st.markdown("---")

# Model comparison section
with st.sidebar.expander("📊 Model Comparison"):
    st.markdown("**Model Capabilities:**")
    for model_id, info in claude_models.items():
        st.markdown(f"• **{info['name']}**: {info['speed']} speed, {info['cost']} cost")
    
    st.markdown("**Recommendations:**")
    st.markdown("• **Quick questions**: Claude 3 Haiku")
    st.markdown("• **General use**: Claude 3.5 Sonnet")
    st.markdown("• **Complex analysis**: Claude 3 Opus")

def generate_response(input_text, model_name):
    model = ChatAnthropic(model_name=model_name, temperature=0.7, api_key=anthropic_api_key)
    
    # Get response with usage information
    response = model.invoke(input_text)
    
    # Extract token usage from response metadata
    if hasattr(response, 'response_metadata') and 'usage' in response.response_metadata:
        usage = response.response_metadata['usage']
        input_tokens = usage.get('input_tokens', 0)
        output_tokens = usage.get('output_tokens', 0)
        
        # Update session state
        st.session_state.total_input_tokens += input_tokens
        st.session_state.total_output_tokens += output_tokens
        st.session_state.total_requests += 1
        
        # Add to request history
        from datetime import datetime
        current_time = datetime.now().strftime("%H:%M:%S")
        request_info = {
            'model': model_name,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': input_tokens + output_tokens,
            'timestamp': current_time
        }
        st.session_state.request_history.append(request_info)
        
        # Keep only last 10 requests in history
        if len(st.session_state.request_history) > 10:
            st.session_state.request_history = st.session_state.request_history[-10:]
    
    st.info(response.content)

# Main content area
st.markdown("### 💬 Chat with Claude")

# Display current model selection
if selected_model_id:
    current_model = claude_models[selected_model_id]
    st.info(f"**Currently using:** {current_model['name']} - {current_model['description']}")

with st.form("my_form"):
    text = st.text_area(
        "Enter your question or prompt:",
        "What are the three key pieces of advice for learning how to code?",
        height=100
    )
    
    col1, col2 = st.columns([1, 4])
    with col1:
        submitted = st.form_submit_button("🚀 Ask Claude", use_container_width=True)
    with col2:
        st.markdown("*Select a different model from the sidebar to change AI capabilities*")

if not anthropic_api_key or not anthropic_api_key.startswith("sk-ant-"):
    st.warning("Please enter a valid Anthropic API key!", icon="⚠")
elif submitted:
    generate_response(text, selected_model_id)
