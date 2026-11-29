variable "location" {
  description = "Azure region to deploy into"
  type        = string
  default     = "denmarkeast"
}

variable "vm_size" {
  description = "Azure VM size (free-tier eligible)"
  type        = string
  default     = "Standard_B2als_v2"
}

variable "public_key_path" {
  description = "Path to SSH public key"
  type        = string
  default     = "~/.ssh/machine-doctor-key.pub"
}