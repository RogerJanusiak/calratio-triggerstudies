# CalRatio Emulation - Data Processing

This branch is setup to allow for the processing of an RDO to an AOD that can be used with the emulation.

## Setup

A config needs to be setup in order to run the jobs. That is because a token and output file location is sent to the condor job through this file. Just run the setup script to get this file created. Then you need to run config.sh on every login.

## Running Data Workflows

These workflows use condor in order to run. CD to the correct folder and run `condor_submit` in order to run the workflow. You need to run the Sim before the AOD step.