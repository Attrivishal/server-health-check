# Apply this phase to the existing repository

This archive is an **overlay**, not a replacement clone. It adds the container-monitoring implementation and replaces the repository README with documentation for both execution paths. Your existing `checkup.sh`, `install.sh`, and `config/service.txt` / `config/thresholds.txt` are intentionally not included or deleted.

1. Make sure you have a local clone of `Attrivishal/server-health-check` and open a terminal in its root directory.
2. Create a working branch:

   ```bash
   git switch -c dawn/container-monitoring-foundation
   ```

3. Extract this archive into the repository root, allowing the new README to replace the old README.
4. Review the changes before committing:

   ```bash
   git status --short
   python3 -m unittest discover -s tests -v
   ```

5. After Docker Desktop is running, validate the Compose configuration and start the stack:

   ```bash
   docker compose config
   docker compose up --build -d
   ```

6. Follow `TESTING_SCENARIOS.md` and record actual results before treating the proposed targets as achieved.

Do not delete the original Bash scripts. They are part of the brownfield starting point and remain available for the Linux host-monitoring path.
