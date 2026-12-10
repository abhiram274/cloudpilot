[cloudpilot_servers]
cloudpilot-host ansible_host=${public_ip} ansible_user=ubuntu ansible_ssh_private_key_file=${ssh_private_key_path}

[cloudpilot_servers:vars]
ansible_python_interpreter=/usr/bin/python3
cloudpilot_env=${environment}
