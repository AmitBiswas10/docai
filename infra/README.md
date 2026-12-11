# Deploy to AWS

Creates one EC2 server, an S3 bucket, two SQS queues, a log group and an IAM role.
It uses AWS credits while it exists. Run `terraform destroy` when you finish.

Push your code to GitHub first: the server clones the `main` branch.

```powershell
cd infra
aws login --profile admin
$ip = (curl.exe -4 -s https://checkip.amazonaws.com).Trim()
terraform init
terraform apply -var "my_ip=$ip"
terraform output -raw api_key
```

The first start takes 10 minutes or more. Then open the `url` output, click **Authorize**
and paste the API key.

- Logs: CloudWatch, log group `/docai/app`
- Shell: EC2 console, select the instance, Connect, Session Manager
- Remove everything: `terraform destroy -var "my_ip=$ip"`

## Limits

- Plain HTTP, so access is limited to your IP address.
- The API key and database password are in Terraform state and EC2 user data.
  Keep the state file private; it is ignored by Git.
- Database and vectors live on the server's disk and are deleted with it.
