import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { Settings } from "../Settings";

const apiMock = vi.hoisted(() => ({
  getLLMSettings: vi.fn(),
  getDataSourceSettings: vi.fn(),
  listLLMModels: vi.fn(),
  updateLLMSettings: vi.fn(),
  updateDataSourceSettings: vi.fn(),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: apiMock,
    isAuthRequiredError: vi.fn(() => false),
  };
});

vi.mock("@/lib/apiAuth", () => ({
  getApiAuthKey: vi.fn(() => ""),
  setApiAuthKey: vi.fn(),
}));

vi.mock("@/components/settings/ChannelSettings", () => ({ ChannelSettings: () => null }));
vi.mock("@/components/settings/SourcePrioritySettings", () => ({
  SourcePrioritySettings: () => null,
}));

const providers = [
  {
    name: "llama-cpp",
    label: "llama.cpp (Local)",
    api_key_env: null,
    base_url_env: "LLAMA_CPP_BASE_URL",
    default_model: "LFM3-1.7B",
    default_base_url: "http://127.0.0.1:8081/v1",
    api_key_required: false,
    auth_type: "api_key",
    model_options: ["LFM3-1.7B"],
  },
  {
    name: "openrouter",
    label: "OpenRouter",
    api_key_env: "OPENROUTER_API_KEY",
    base_url_env: "OPENROUTER_BASE_URL",
    default_model: "deepseek/deepseek-v4-pro",
    default_base_url: "https://openrouter.ai/api/v1",
    api_key_required: true,
    auth_type: "api_key",
  },
  {
    name: "nvidia",
    label: "NVIDIA Build (NIM)",
    api_key_env: "NVIDIA_API_KEY",
    base_url_env: "NVIDIA_BASE_URL",
    default_model: "nvidia/nemotron-3-ultra-550b-a55b",
    default_base_url: "https://integrate.api.nvidia.com/v1",
    api_key_required: true,
    auth_type: "api_key",
  },
];

function llmSettings(overrides = {}) {
  return {
    provider: "llama-cpp",
    model_name: "LFM3-1.7B",
    base_url: "http://127.0.0.1:8081/v1",
    api_key_env: null,
    api_key_configured: false,
    api_key_required: false,
    temperature: 0,
    timeout_seconds: 120,
    max_retries: 2,
    reasoning_effort: "",
    sse_timeout_seconds: 300,
    env_path: "~/.vibe-trading/.env",
    providers,
    saved_base_urls: { "llama-cpp": "http://127.0.0.1:8081/v1" },
    ...overrides,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  apiMock.getDataSourceSettings.mockResolvedValue({});
  apiMock.listLLMModels.mockResolvedValue({
    provider: "llama-cpp",
    models: ["LFM3-1.7B"],
    source: "default",
    warning_code: null,
  });
});

it("shows llama.cpp as a local provider and keeps its saved endpoint", async () => {
  apiMock.getLLMSettings.mockResolvedValue(llmSettings());
  render(<Settings />);
  expect(await screen.findByDisplayValue("llama.cpp (Local)")).toBeInTheDocument();
  expect(screen.getByDisplayValue("http://127.0.0.1:8081/v1")).toBeInTheDocument();
  expect(screen.getByText("Start llama-server on this machine. The default endpoint is http://127.0.0.1:8081/v1 and no API key is required.")).toBeInTheDocument();

  fireEvent.change(screen.getByDisplayValue("llama.cpp (Local)"), { target: { value: "nvidia" } });
  expect(screen.getByDisplayValue("NVIDIA Build (NIM)")).toBeInTheDocument();
  fireEvent.change(screen.getByDisplayValue("NVIDIA Build (NIM)"), { target: { value: "openrouter" } });
  expect(screen.getByDisplayValue("OpenRouter")).toBeInTheDocument();

  fireEvent.change(screen.getByDisplayValue("OpenRouter"), { target: { value: "llama-cpp" } });
  await waitFor(() => expect(screen.getByDisplayValue("http://127.0.0.1:8081/v1")).toBeInTheDocument());
});
