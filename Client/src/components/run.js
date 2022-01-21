import React, { useState, useRef, useEffect } from 'react';
import {
  Typography,
  Slider,
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Grid
} from '@material-ui/core';
import ExpandMoreIcon from '@material-ui/icons/ExpandMore';
import { makeStyles, useTheme, ThemeProvider  } from '@material-ui/core/styles';

// usestyles makes styles out of the theme
const useStyles = makeStyles((app_theme) => ({
  canvas: {
    padding: '30',
  },
}));

const Run = ({ planId, runId, token, useStyles }) => {
  const classes = useStyles();
  const [expanded, setExpanded] = useState(false);
  const [steps, setSteps] = useState([]);
  const [step, setStep] = useState();
  const [perm_segs, setPermSegs] = useState([]); // 'segs' is generally 'the segs to draw'
  const [temp_segs, setTempSegs] = useState([]); // 'segs' is generally 'the segs to draw'
  const [sec_segs, setSecSegs] = useState([]);
  const [topo_segs, setTopoSegs] = useState([]);
  const canvasRef = useRef()
  const app_theme = useTheme();
  //const steps = JSON.parse(run.result)['steps'];
  //console.log(steps)
  //console.log(steps.length)
  // const maxsteps = steps.length;

  let xoff = 500;
  let yoff = 400;

  function updateSegs(){
    console.log('updating, step: ', step)
    if (steps.length > 0) {
      let perm_segs = []
      let temp_segs = []
      let sec_segs = []
      let topo_segs = []

      for (var i = 0; i < step; i++) {
         if (steps[i]['permanent']){
             for (var seg of JSON.parse(steps[i]['permanent'])) {
                  perm_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
                }
             }

         if (steps[i]['secondary']){
             for (var seg of JSON.parse(steps[i]['secondary'])) {
                  sec_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
                }
             }

         if (steps[i]['topo_segs']){
           for (var seg of JSON.parse(steps[i]['topo_segs'])) {
               topo_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
               }
           }
         }

          setPermSegs(perm_segs)
          setSecSegs(sec_segs)
          setTopoSegs(topo_segs)
  }
  }
/*
var myHeaders = new Headers();
myHeaders.append("Authorization", "eyJraWQiOiJnN2c3aWFueExVcENxdjFhWjNcL0JPXC9FQzlEZ1cyQU4xTjRvZjlJV0s2UFU9IiwiYWxnIjoiUlMyNTYifQ.eyJzdWIiOiIzZGE2OWYyOC0wMmM1LTQ3NDAtYjBkYi1mMjUzZDkyNmRjYTciLCJlbWFpbF92ZXJpZmllZCI6dHJ1ZSwiaXNzIjoiaHR0cHM6XC9cL2NvZ25pdG8taWRwLnVzLXdlc3QtMi5hbWF6b25hd3MuY29tXC91cy13ZXN0LTJfT2N1YVVMRWtLIiwiY29nbml0bzp1c2VybmFtZSI6IjNkYTY5ZjI4LTAyYzUtNDc0MC1iMGRiLWYyNTNkOTI2ZGNhNyIsIm9yaWdpbl9qdGkiOiIxOWMzYTQ1OC0xMTIyLTQzMTAtOWE0MS1kOGVjZmYyMzIyNDMiLCJhdWQiOiJiZnEzYXRrOHZia2htOW9pcmtic3U0bmdkIiwiZXZlbnRfaWQiOiJiOWNmNTRiYi1iMWMzLTRlZTUtODc3ZS1lZTg0ODdjODdjNTkiLCJ0b2tlbl91c2UiOiJpZCIsImF1dGhfdGltZSI6MTYyODg2Nzk3NiwiZXhwIjoxNjI4ODgyNDk2LCJpYXQiOjE2Mjg4Nzg4OTYsImp0aSI6ImE0MGZjMzdmLWQ4MzAtNDgzMS1iNThjLTQ4MjVmYjAwNzFkYiIsImVtYWlsIjoicmVlZC53YWx0b25AZ21haWwuY29tIn0.kQq4XP3YrXFUzniYsAPgxzvb80hqawMRPgsCF-3nFLaliaVYedg4Q5cgvHVRXM9kF-NL_W7s_0qWwB991H7F8rzD3lACxd6ZtL5YoSbEiqND_zSuou1_WJ977K7zNPwUoCxy6zvInkKQTGdx7xWal5ScmXtvw2I62ei8-F18ACVby8EYmhYkfkcZredrWPxwafvpEulsSW4UEIzQ_2foNCquwbY7GaFl3Z4nt08az9zquAJbNg48XvQ_FlK29uxNsWFgkLr0NwMBBW3UMmBT9q_vKICmdDWWO6zNG2Fp9hIm6ESHsOrBkBAE_Z8h_y_gmjchnTT5l1SWpq0KCMt2cw");

var requestOptions = {
  method: 'GET',
  headers: myHeaders,
  redirect: 'follow'
};

fetch("https://mtnapi.thebadsoftwareclub.net/runs/23b68c8b-ff33-4523-b791-b77e0c15e26b", requestOptions)
  .then(response => response.text())
  .then(result => console.log(result))
  .catch(error => console.log('error', error));
 */

  async function getSegs(){
    console.log('getting segs for run: ',runId )
    let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/runs/${runId}`)

    const resp = await fetch(url, {
      headers: {
        Authorization: `${token}`,
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
    });

  //  const json = await resp.json()
        .then((json) => {
          const steps = JSON.parse(JSON.stringify(json))
          let perm_segs = []
          let temp_segs = []
          let sec_segs = []
          let topo_segs = []

          for (var i = 0; i < steps.length; i++) {
            if (steps[i]['permanent']){
                for (var seg of JSON.parse(steps[i]['permanent'])) {
                     perm_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
                   }
                }

            if (steps[i]['secondary']){
                for (var seg of JSON.parse(steps[i]['secondary'])) {
                     sec_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
                   }
                }

            if (steps[i]['topo_segs']){
              for (var seg of JSON.parse(steps[i]['topo_segs'])) {
                   topo_segs.push("M" + (seg[0][0] + xoff) + " " + (seg[0][1] + yoff) + " L" + (seg[1][0] + xoff) + " " + (seg[1][1] + yoff) + " Z");
                 }
              }
            }

          setStep(steps.length)
          setSteps(steps)

          setPermSegs(perm_segs)
          setSecSegs(sec_segs)
          setTopoSegs(topo_segs)
          //setRuns(json.runs.Items);
          //setShowRuns(true);
        });

        resp.json()
            .catch(console.error)
            .catch(console.log)
  }
  //handlers
  const handleSliderChange = (event, newValue) => {
    setStep(newValue);
  };

  const handleRunPanelChange = ()  => {
    if (expanded) {
      setExpanded(false);
    } else {
      setExpanded(true);
    }
  };

  //Effect hooks
  useEffect(updateSegs, [step]);

  useEffect(getSegs, []);


    return (
        <>
          {steps &&
          <Grid
              container
              direction="column"

              justifyContent="space-between"
              alignItems="stretch"
          >

            <Grid item>

              {step &&
              <Slider
                  defaultValue={step}
                  aria-labelledby="discrete-slider"
                  valueLabelDisplay="auto"
                  step={1}
                  marks
                  min={1}
                  max={steps.length}
                  onChangeCommitted={handleSliderChange}
              />
              }
            </Grid>
            <Grid
                container
                direction="row"
                justifyContent="center"

            >
              <Grid item>

                <svg width="1000" height="800">
                  <g stroke="grey" strokeWidth="2">
                    {temp_segs.map((seg, key) =>
                        <path d={seg} key={key}/>
                    )}
                  </g>
                  <g stroke="black" strokeWidth="1">
                    {perm_segs.map((seg, key) =>
                        <path d={seg} key={key}/>
                    )}
                  </g>
                  <g stroke="red" strokeWidth="1">
                    {sec_segs.map((seg, key) =>
                        <path d={seg} key={key}/>
                    )}
                  </g>
                  <g stroke="green" strokeWidth="1">
                    {topo_segs.map((seg, key) =>
                        <path d={seg} key={key}/>
                    )}
                  </g>

                </svg>

              </Grid>
            </Grid>
          </Grid>
          }
          </>
    );
};

export default Run;
