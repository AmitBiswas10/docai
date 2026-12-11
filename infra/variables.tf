variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "profile" {
  description = "AWS CLI profile used by 'aws login'"
  type        = string
  default     = "admin"
}

variable "my_ip" {
  description = "Your public IPv4 address. Only this address can reach the app."
  type        = string

  validation {
    condition     = can(cidrnetmask("${var.my_ip}/32"))
    error_message = "my_ip must be a plain IPv4 address, such as 203.0.113.5."
  }
}

variable "instance_type" {
  type    = string
  default = "m7i-flex.large"
}

variable "repo_url" {
  type    = string
  default = "https://github.com/AmitBiswas10/docai.git"
}

variable "llm_model" {
  type    = string
  default = "hf.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
}
