variable "region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "project" {
  description = "Project name, used in resource names and tags"
  type        = string
  default     = "pdfmerge"
}

variable "instance_type" {
  description = "EC2 size. t3.micro (1 GB) is free tier; use t3.small (2 GB) if your plan covers it"
  type        = string
  default     = "t3.micro"
}

variable "allowed_cidr" {
  description = "Your public IP in CIDR form (e.g. 203.0.113.10/32). Only this IP can reach the app"
  type        = string
}

variable "alarm_period" {
  description = "Seconds per alarm check. Keep 60 on real AWS; 10 gives a faster demo on Floci"
  type        = number
  default     = 60
}

variable "monthly_budget_usd" {
  description = "Monthly spending limit in USD. Alerts are sent before and when it is reached"
  type        = number
  default     = 5
}

variable "alert_email" {
  description = "Email address that receives the budget alerts"
  type        = string

  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+\\.[^@ ]+$", var.alert_email))
    error_message = "Enter a valid email address."
  }
}