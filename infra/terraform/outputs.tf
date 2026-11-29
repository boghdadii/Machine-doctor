output "instance_public_ip" {
  description = "Public IP address of the Machine Doctor VM"
  value       = azurerm_public_ip.public_ip.ip_address
}

output "ssh_command" {
  description = "SSH command to connect to the VM"
  value       = "ssh -i ~/.ssh/machine-doctor-key ubuntu@${azurerm_public_ip.public_ip.ip_address}"
}