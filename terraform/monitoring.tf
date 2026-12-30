# ---------------- App logs and error alarm in CloudWatch ----------------
resource "aws_cloudwatch_log_group" "app" {
  name              = "/${var.project}/app"
  retention_in_days = 7
}

# Count every log event that contains ERROR
resource "aws_cloudwatch_log_metric_filter" "errors" {
  name           = "${var.project}-errors"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "ERROR"

  metric_transformation {
    name      = "AppErrors"
    namespace = var.project
    value     = "1"
  }
}

# Go into ALARM when there is at least 1 error within a minute
resource "aws_cloudwatch_metric_alarm" "errors" {
  alarm_name          = "${var.project}-errors"
  alarm_description   = "The app logged at least one error in the last minute"
  namespace           = var.project
  metric_name         = "AppErrors"
  statistic           = "Sum"
  period              = var.alarm_period
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
}